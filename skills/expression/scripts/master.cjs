// One clean base, one copy of each reusable part and one visibility comp per pose.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { createRequire } = require("node:module");
const assert = require("node:assert/strict");
const tools = createRequire(path.resolve(process.argv[2], "package.json"));
const sharp = tools("sharp");
const psd = tools("ag-psd");
const root = path.resolve(process.argv[3]);
const manifest = JSON.parse(fs.readFileSync(path.join(root, "manifest.json"), "utf8"));
const [width, height] = manifest.size;
const poses = Object.entries(manifest.poses);
const stack = [["base", {role: "Base", bounds: [0, 0, width, height]}], ...Object.entries(manifest.layers)];
const comps = poses.map(([key, pose], i) => ({
  id: 70001 + i, name: pose.label + " (" + key + ")", capturedInfo: 1,
}));
const enabled = (key, i) => key === "base" || Object.values(poses[i][1].parts).includes(key);
sharp.cache(false);
psd.initializeCanvas(() => { throw Error("Unexpected canvas"); },
  (w, h) => ({width: w, height: h, data: new Uint8ClampedArray(w * h * 4)}));

async function pixels(file) {
  const {data, info} = await sharp(path.join(root, file)).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  return {width:info.width, height:info.height,
    data:new Uint8ClampedArray(data.buffer, data.byteOffset, data.length)};
}

async function write(file) {
  const children = [];
  for (const [key, item] of stack) {
    const [left, top, w, h] = item.bounds;
    const imageData = await pixels("layers/" + key + ".png");
    assert.deepEqual([imageData.width, imageData.height], [w, h]);
    const settings = comps.map(({id}, i) => ({compList:[id], enabled:enabled(key, i)}));
    settings.push({compList:[0], enabled:enabled(key, 0)});
    children.push({
      name:key === "base" ? "Base" : item.role + "_" + key.slice(1,9),
      id:children.length + 1, left, top, imageData, hidden:!enabled(key, 0),
      comps:{originalEffectsReferencePoint:{x:0,y:0}, settings},
    });
  }
  const imageData = await pixels("exports/native/" + poses[0][0] + ".png");
  const doc = {width, height, children, imageData,
    imageResources:{layerComps:{list:comps, lastApplied:comps[0].id}}};
  fs.writeFileSync(file, psd.writePsdBuffer(doc, {generateThumbnail:false, noBackground:true}), {flag:"wx"});
}

function over(canvas, layer) {
  const {left, top, imageData:{width:w, height:h, data}} = layer;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y*w+x)*4, a = data[i+3];
    if (!a) continue;
    const j = ((top+y)*width+left+x)*4;
    assert.equal(canvas[j+3], 255, "Ink must stay inside the opaque face.");
    for (let channel = 0; channel < 3; channel++)
      canvas[j+channel] = Math.round((canvas[j+channel]*(255-a) + data[i+channel]*a)/255);
  }
}

async function verify(file) {
  const doc = psd.readPsd(fs.readFileSync(file), {useImageData:true, skipCompositeImageData:true,
    skipThumbnail:true, skipLinkedFilesData:true});
  const list = doc.imageResources.layerComps.list;
  assert.equal(list.length, comps.length);
  assert.equal(doc.children.length, stack.length);
  for (const [i, layer] of doc.children.entries()) {
    const [key, item] = stack[i];
    assert.deepEqual([layer.left,layer.top,layer.imageData.width,layer.imageData.height], item.bounds);
    const original = await pixels("layers/" + key + ".png");
    assert(Buffer.from(layer.imageData.data).equals(Buffer.from(original.data)), "PSD ink changed: " + key);
    assert.equal(!!layer.hidden, !enabled(key, 0));
  }
  for (const [i, comp] of list.entries()) {
    assert.equal(comp.name, comps[i].name);
    assert.equal(comp.id, comps[i].id);
    const rendered = Buffer.from(doc.children[0].imageData.data);
    for (const [j, layer] of doc.children.entries()) {
      const state = layer.comps.settings.find(s => s.compList.includes(comp.id));
      assert.equal(state.enabled, enabled(stack[j][0], i));
      if (j && state.enabled) over(rendered, layer);
    }
    const target = await pixels("exports/native/" + poses[i][0] + ".png");
    assert(rendered.equals(Buffer.from(target.data)), "Comp does not match PNG: " + comp.name);
  }
}
const file = path.join(root, "masters/Expressions.psd");
write(file).then(() => verify(file)).catch(e => { console.error(e); process.exitCode=1; });
