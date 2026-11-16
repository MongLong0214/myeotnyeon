// usage: node art/render.cjs <AUDIT|BA> <kind,...> <outdir>   (own bundle dir, so it never collides with ../render.cjs)
const path=require('node:path'),fs=require('node:fs');
const W=path.resolve(__dirname,'../../..'),root=path.join(W,'production/compositor');
const req=require('node:module').createRequire(path.join(root,'package.json'));
req('./src/v4/offline.cjs');
const {bundle}=req('@remotion/bundler'),{selectComposition,renderStill}=req('@remotion/renderer');
(async()=>{
 const [id,kinds,out]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});
 const serveUrl=await bundle({entryPoint:path.join(__dirname,'entry.tsx'),outDir:process.env.ART_BUNDLE||path.join(require('node:os').tmpdir(),'bc-art-bundle'),publicDir:path.join(__dirname,'../public'),webpackOverride:c=>({...c,cache:false,resolve:{...c.resolve,modules:[path.join(root,'node_modules'),'node_modules']}})});
 const base={serveUrl,browserExecutable:path.join(root,'src/v4spike/chromium.sh'),logLevel:'error'};
 for(const kind of kinds.split(',')){const o={...base,inputProps:{kind}};const comp=await selectComposition({...o,id});await renderStill({...o,composition:comp,frame:0,output:path.join(out,`${id.toLowerCase()}_${kind}.png`),imageFormat:'png'});console.log(id,kind);}
})().catch(e=>{console.error(String(e).slice(0,3000));process.exit(1)});
