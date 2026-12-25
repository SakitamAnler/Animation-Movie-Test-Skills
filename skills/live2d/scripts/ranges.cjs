// Read parameter limits with a trusted, separately installed official Cubism Core.
const fs = require("node:fs");
const path = require("node:path");
const { createRequire } = require("node:module");
const file = path.resolve(process.env.CUBISM_CORE);
const src = fs.readFileSync(file, "utf8");
const getCore = new Function("require", "__dirname", "__filename", "module", "exports",
    src + "\nreturn Live2DCubismCore;");
const C = getCore(createRequire(file), path.dirname(file), file, {exports:{}}, {});
const raw = fs.readFileSync(process.argv[2]);
const bytes = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength);

setTimeout(() => {
    if (C.Memory?.initializeAmountOfMemory) C.Memory.initializeAmountOfMemory(128 * 1024 * 1024);
    const consistent = C.Moc.hasMocConsistency || C.Moc.prototype.hasMocConsistency;
    if (!consistent || !consistent.call(C.Moc, bytes)) throw Error("Failed consistency check");
    const moc = C.Moc.fromArrayBuffer(bytes);
    const model = C.Model.fromMoc(moc);
    const p = model.parameters;
    const ranges = Object.fromEntries(Array.from(p.ids, (id, i) =>
        [id, [p.minimumValues[i], p.maximumValues[i], p.defaultValues[i]]]));
    fs.writeFileSync(process.argv[3], JSON.stringify(ranges, null, 2) + "\n", {flag:"wx"});
}, 100);
