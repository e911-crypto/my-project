// node catimg.js <папка с zdata.json, zimg.b64, decoder.js> <id> [<id>...] — рисунки каталога HD785-7 в PBM (1177×1500, 1 бит)
const fs=require('fs'),path=require('path');const dir=path.resolve(process.argv[2]);
const D=JSON.parse(fs.readFileSync(path.join(dir,'zdata.json'),'utf8'));
const blob=Buffer.from(fs.readFileSync(path.join(dir,'zimg.b64'),'utf8'),'base64');
const dec=require(path.join(dir,'decoder.js'))(Buffer.from(D.prior,'base64'),Buffer.from(D.seen,'base64'));
const OFF=[0];D.lens.forEach(n=>OFF.push(OFF[OFF.length-1]+n));
const W=1177,H=1500,PW=W+8;
for(const a of process.argv.slice(3)){const k=D.ids[a];const im=dec(blob.subarray(OFF[k],OFF[k+1]));
  const rb=Math.ceil(W/8),out=Buffer.alloc(rb*H);
  for(let y=0;y<H;y++){const r=(y+2)*PW+4;for(let x=0;x<W;x++)if(im[r+x])out[y*rb+(x>>3)]|=128>>(x&7)}
  fs.writeFileSync(path.join(dir,'fig_'+a+'.pbm'),Buffer.concat([Buffer.from(`P4\n${W} ${H}\n`),out]));console.log('ok',a)}
