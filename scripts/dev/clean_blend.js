// Убирает из .blend имя пользователя компьютера (пути вида /Users/<имя>/… и C:\Users\<имя>\…).
// Запуск: node scripts/dev/clean_blend.js исходный.blend результат.blend   (Node 22.15+)
// Имя заменяется строкой той же длины, пересжимаются только затронутые кадры — модель не меняется.
const zlib = require('zlib'), fs = require('fs');
const [, , input, output] = process.argv;
if (!input || !output) { console.error('node clean_blend.js исходный.blend результат.blend'); process.exit(2); }
const file = fs.readFileSync(input);
const packed = file.length > 9 && file.readUInt32LE(file.length - 4) === 0x8F92EAB1;
if (!packed && file.subarray(0, 7).toString() !== 'BLENDER') { console.error('Не похоже на .blend'); process.exit(1); }

const frames = [], parts = [];
let count = 0, table = 0, pos = 0;
if (packed) {                                   // zstd с таблицей кадров в конце файла
  if (file[file.length - 5] !== 0) { console.error('Незнакомый формат таблицы кадров'); process.exit(1); }
  count = file.readUInt32LE(file.length - 9);
  table = file.length - 9 - 8 * count;
  for (let i = 0; i < count; i++) {
    const size = file.readUInt32LE(table + 8 * i);
    frames.push(file.subarray(pos, pos + size));
    parts.push(zlib.zstdDecompressSync(frames[i]));
    pos += size;
  }
}
const data = packed ? Buffer.concat(parts) : Buffer.from(file);

// 1) имена из путей, 2) все их вхождения
const names = new Set();
for (const m of data.toString('latin1').matchAll(/(?:\/Users\/|\/home\/|[A-Za-z]:\\Users\\)([^\/\\\0"]{2,64})/g)) names.add(m[1]);
for (const skip of ['Shared', 'Public', 'user']) names.delete(skip);
let replaced = 0;
for (const name of names) {
  if (/^user_*$/.test(name)) continue;
  const from = Buffer.from(name, 'latin1'), to = Buffer.from('user'.padEnd(from.length, '_').slice(0, from.length));
  for (let at = data.indexOf(from); at >= 0; at = data.indexOf(from, at + from.length)) { to.copy(data, at); replaced++; }
}
if (packed) {
  const sizes = Buffer.alloc(8 * count);
  for (let i = 0, off = 0; i < count; i++) {
    const n = parts[i].length, now = data.subarray(off, off + n);
    if (!now.equals(parts[i])) frames[i] = zlib.zstdCompressSync(now, { pledgedSrcSize: n });
    sizes.writeUInt32LE(frames[i].length, 8 * i);
    sizes.writeUInt32LE(n, 8 * i + 4);
    off += n;
  }
  fs.writeFileSync(output, Buffer.concat([...frames, file.subarray(pos, table), sizes, file.subarray(file.length - 9)]));
} else fs.writeFileSync(output, data);
console.log(`Имён: ${names.size}, замен: ${replaced}. Записан ${output}`);
