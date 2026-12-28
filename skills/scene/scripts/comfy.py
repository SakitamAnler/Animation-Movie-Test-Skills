"""Local-only ComfyUI API workflow check, receipt, recovery and image collection."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit, urlencode, quote
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request
from uuid import uuid4

from scene import need, read, atomic_text, header

LOCAL = {"127.0.0.1", "localhost", "::1"}
MODEL = {"unet_name", "clip_name", "vae_name", "lora_name", "ckpt_name", "control_net_name", "upscale_model", "diffusion_model"}
SAFE = re.compile(r"^[a-zA-Z0-9._-]+$")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Client:
    def __init__(self, url):
        a = urlsplit(url)
        need(a.scheme == "http" and a.hostname in LOCAL and not (a.username or a.password or a.query or a.fragment) and a.path in ("", "/") and a.port, "指定本机 ComfyUI 端口，如 http://127.0.0.1:8188")
        self.base = url.rstrip("/")
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def upload(self, payload: bytes, filename: str):
        boundary = "scene"+uuid4().hex
        data = (f'--{boundary}\r\nContent-Disposition: form-data; name="type"\r\n\r\ninput\r\n'
                f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{filename}"\r\n'
                'Content-Type: image/png\r\n\r\n').encode() + payload + f"\r\n--{boundary}--\r\n".encode()
        req = Request(self.base+"/upload/image",data=data,
                      headers={"Content-Type":"multipart/form-data; boundary="+boundary})
        with self.opener.open(req, timeout=75) as r:
            result=json.load(r)
        need(result["type"]=="input" and not result.get("subfolder") and SAFE.fullmatch(result["name"].replace(" ","_").replace("(","_").replace(")","_")), "未得到可用的本地文件名")
        return result["name"]

    def call(self, route, body=None, raw=False):
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
        req = Request(self.base+route, data=data, headers={"Content-Type":"application/json"} if data else {})
        try:
            with self.opener.open(req, timeout=75) as r:
                return r.read() if raw else json.load(r)
        except HTTPError as e:
            raise ValueError(f"ComfyUI HTTP {e.code} {e.read(800).decode(errors='replace')}") from e


def preflight(graph, info, staged=()):
    need(isinstance(graph,dict) and graph and "nodes" not in graph, "需要 API 格式的节点字典，请从 ComfyUI 导出 API 工作流")
    problems, outputs, custom = [], [], set()
    for k,n in graph.items():
        need(isinstance(n,dict) and "class_type" in n and isinstance(n.get("inputs"),dict), "无效的 API 节点 "+str(k))
        t = n["class_type"]
        if t not in info:
            problems.append(f"缺少节点 {k} {t}")
            continue
        spec=info[t]
        if spec.get("api_node") or spec.get("category","").startswith("api/"):
            problems.append(f"只允许本地推理，移除外部 API 节点 {t}")
        if spec.get("python_module","").startswith("custom_nodes"):
            custom.add(t)
        if t=="SaveImage":
            outputs.append(k)
            prefix=n["inputs"].get("filename_prefix","")
            need(isinstance(prefix,str) and prefix and ":" not in prefix and "\\" not in prefix and ".." not in prefix and not prefix.startswith("/"),"请用本地相对保存前缀")
        fields=spec["input"].get("required",{})
        for field in fields:
            if field not in n["inputs"] and not spec.get("accept_all_inputs"):
                problems.append(f"节点 {k} 缺少 {field}")
        for label,v in n["inputs"].items():
            if isinstance(v,list) and len(v)==2 and isinstance(v[0],str) and isinstance(v[1],int):
                if v[0] not in graph:
                    problems.append(f"节点 {k} 的来源 {v[0]} 不存在")
            if label in MODEL or (label=="image" and t in ("LoadImage","LoadImageMask") and k not in staged):
                options=fields.get(label,[])
                if options and isinstance(options[0],list) and isinstance(v,str) and v not in options[0]:
                    problems.append(f"节点 {k} 本机找不到 {label}={v}")
    need(outputs, "没有 SaveImage 输出节点")
    need(not problems, "\n".join(problems))
    return sorted(outputs),sorted(custom)


def store(folder, name, obj):
    atomic_text(folder/name, json.dumps(obj,ensure_ascii=False,indent=2)+"\n")


def collect(client, folder, timeout):
    receipt=read(folder/"receipt.json")
    pid=receipt['prompt_id']
    need(client.base==receipt["server"] and SAFE.fullmatch(pid), "回执与本地服务不匹配")
    end=time.monotonic()+timeout
    while True:
        item=client.call('/history/'+quote(pid)).get(pid)
        if item:
            status=item.get("status",{})
            if status.get("status_str") in ("error","failed","interrupted"):
                errors=[m[1].get("exception_message",m[0]) for m in status.get("messages",[]) if m[0] in ("execution_error","execution_interrupted")]
                store(folder,"failure.json",{"prompt_id":pid,"errors":errors})
                raise ValueError(f"运行失败，保留回执 {pid} {str(errors)[:550]}")
            if status.get("completed"):
                break
        if time.monotonic()>end:
            raise TimeoutError("本次等待结束，保留任务。用 --resume 及原目录继续核对，不重复提交。")
        time.sleep(1.5)
    found=[]
    for key in receipt["nodes"]:
        for i,img in enumerate(item["outputs"].get(key,{}).get("images",[])):
            need(img.get("type")=="output" and img["filename"].lower().endswith(".png"),"需要正式 PNG 输出")
            query={q:img.get(q,"") for q in ("filename","subfolder","type")}
            payload=client.call("/view?"+urlencode(query),raw=True)
            name=f'candidate-{len(found)+1:02d}.png'
            path=folder/name
            if path.exists():
                need(path.read_bytes()==payload,"同名候选稿已变更，先备份")
            else:
                with path.open("xb") as f:
                    f.write(payload)
            w,h,_=header(path)
            found.append(dict(file=name,node=key,output=query,width=w,height=h,sha256=hashlib.sha256(payload).hexdigest()))
            print(name,w,h)
    need(found,"没有取回指定任务的 PNG")
    receipt["images"]=found
    store(folder,"receipt.json",receipt)
    if receipt.get("size"):
        need(all([r["width"],r["height"]]==receipt["size"] for r in found),"尺寸和目标不同，保留候选，勿用作正式画面")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("workflow",nargs="?",type=Path)
    p.add_argument("--server",default=os.environ.get("COMFY_URL","http://127.0.0.1:8188"))
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--submit",type=Path,help="New isolated receipt directory. Without this option preflight only.")
    modes.add_argument("--resume",type=Path,help="Collect an existing receipt, never resubmit.")
    p.add_argument("--timeout",type=int,default=2400)
    p.add_argument("--size",type=int,nargs=2)
    p.add_argument("--set",action="append",default=[],metavar="NODE.INPUT=JSON")
    p.add_argument("--text",action="append",default=[],metavar="NODE=TEXT_FILE")
    p.add_argument("--input",action="append",default=[],metavar="LOAD_NODE=PNG_PATH",
                   help="Stage a PNG on this loopback server only when submitting. Existing inputs are preserved.")
    p.add_argument("--allow-custom",action="append",default=[],metavar="REVIEWED_NODE_TYPE")
    a=p.parse_args()
    client=Client(a.server)
    if a.resume:
        need(not (a.workflow or a.set or a.text or a.size or a.input),"恢复时只使用原回执和相同端口")
        return collect(client,a.resume,a.timeout)
    need(a.workflow,"指定 API 版工作流 JSON")
    graph=read(a.workflow)
    if isinstance(graph,dict) and isinstance(graph.get("prompt"),dict):
        graph=graph["prompt"]
    for patch in a.set:
        ref,value=patch.split("=",1)
        k,label=ref.split(".",1)
        need(label in graph[k]["inputs"],"不能添加未知输入 "+ref)
        graph[k]["inputs"][label]=json.loads(value)
    for sub in a.text:
        key,name=sub.split("=",1)
        need("text" in graph[key]["inputs"],"找不到提示词输入")
        graph[key]["inputs"]["text"]=Path(name).read_text("utf-8-sig")
    staged={}
    for sub in a.input:
        key,name=sub.split("=",1)
        need(graph[key]["class_type"] in ("LoadImage","LoadImageMask") and key not in staged,"选择不同的 LoadImage / LoadImageMask 节点")
        local=Path(name)
        w,h,_=header(local)
        payload=local.read_bytes()
        digest=hashlib.sha256(payload).hexdigest()
        staged[key]=(payload,dict(sha256=digest,width=w,height=h))
        graph[key]["inputs"]["image"]="scene-"+digest[:24]+".png"
        for node in graph.values():
            if node["class_type"]=="ImageScale":
                fields=node["inputs"]
                if fields.get("image")==[key,0] and isinstance(fields.get("width"),int) and isinstance(fields.get("height"),int):
                    tw,th=fields["width"],fields["height"]
                    need(not tw or not th or w*th==h*tw, "输入与目标宽高比不同，请先确认构图，禁止静默拉伸")
    nodes,custom=preflight(graph,client.call("/object_info"),staged)
    print(f"预检通过 {len(graph)} 个节点，保存节点 {nodes}，外部安装节点 {custom}")
    if a.submit:
        need(set(custom).issubset(a.allow_custom),"请先核对外部安装节点，再用 --allow-custom 逐项指定")
        folder=a.submit.resolve()
        folder.mkdir(parents=True,exist_ok=False)
        for k,(payload,_) in staged.items():
            fields=graph[k]["inputs"]
            fields["image"]=client.upload(payload,fields["image"])
        store(folder,"workflow.json",graph)
        response=client.call("/prompt",{"prompt":graph,"client_id":str(uuid4())})
        pid=response["prompt_id"]
        receipt={"server":client.base,"prompt_id":pid,"nodes":nodes,"size":a.size,
                 "inputs":{k:v[1] for k,v in staged.items()},
                 "workflow_sha256":hashlib.sha256((folder/"workflow.json").read_bytes()).hexdigest()}
        store(folder,"receipt.json",receipt)
        print("已提交",pid,flush=True)
        collect(client,folder,a.timeout)


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError,IndexError) as e:
        sys.exit(f"ComfyUI 未完成 {e}")
