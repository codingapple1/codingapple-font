const sharp = require('sharp'), path=require('path'), fs=require('fs')
const root=path.dirname(__dirname)
async function run(){
 const dir=path.join(root,'Jamo')
 for(const name of fs.readdirSync(dir).filter(n=>n.endsWith('.svg'))){
   await sharp(path.join(dir,name)).png().toFile(path.join(dir,name.replace('.svg','.png')))
 }
 for (let file of ['Hello','Hello-2','Jamo','Numbers','Alphabet']){
   const src=path.join(root,file+'.svg')
   await sharp(src).png().toFile(path.join(root,file+'.png'))
   await sharp(src).resize(file==='Hello'?1560:820).flatten({background:'#fff'}).png().toFile(path.join(__dirname,file+'-check.png'))
 }
}
run().catch(e=>{console.error(e);process.exitCode=1})
