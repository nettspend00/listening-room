import { build } from 'esbuild';
await build({ entryPoints: ['src/main.js'], bundle: true, format: 'esm', outfile: 'public/app.js', minify: true, target: 'es2022', legalComments: 'none', alias: { 'three/addons': './node_modules/three/examples/jsm' } }); console.log('built public/app.js');
