import { mkdir, cp } from 'node:fs/promises';
const source = new URL('./src/', import.meta.url);
export const output = new URL('./dist/', import.meta.url);
await mkdir(output, {recursive: true});
await cp(source, output, {recursive: true});
console.log('Сборка HTML, CSS, JS и изображений завершена: dist/');
