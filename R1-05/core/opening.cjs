// 把開場圖示縮成外殼要用的四種大小，縮法和 expo-splash-screen 相同，兩邊的圖才會逐位元一致。
// 用法：在 R1-05/NoteOnce-Expo-R105 裝好套件後，node ../core/opening.cjs。結果已提交，換圖示時才要重做。
const fs=require('node:fs'),path=require('node:path'),app=path.resolve(__dirname,'../NoteOnce-Expo-R105');
process.env.EXPO_IMAGE_UTILS_NO_SHARP='1';
const {generateImageAsync}=require(require.resolve('@expo/image-utils',{paths:[app]}));
(async()=>{
 for(const n of [1,2,3,4]){
  const {source}=await generateImageAsync({projectRoot:app},{src:path.join(__dirname,'assets/splash.png'),width:92*n,height:92*n});
  fs.writeFileSync(path.join(app,'assets/opening'+(n>1?'@'+n+'x':'')+'.png'),source)
 }
})();
