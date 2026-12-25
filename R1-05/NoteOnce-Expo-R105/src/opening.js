// 開場畫面。圖示的大小與位置都和系統開場相同，換過來時看不出跳動。兩份外殼共用。
import React,{useEffect,useRef,useState} from 'react';
import {AccessibilityInfo,Animated,Image,Platform,StyleSheet,Text} from 'react-native';
import * as Splash from 'expo-splash-screen';
import {t} from './language';
// 圖片比畫面晚一兩格才畫出來。先留住系統開場，圖示畫好才收，圖示不會閃一下。
Splash.preventAutoHideAsync().catch(()=>{});
const reveal=()=>Splash.hide();
export function Opening({ready,dark}){
 const [gone,setGone]=useState(ready),[slow,setSlow]=useState(false);
 const layer=useRef(new Animated.Value(1)).current,words=useRef(new Animated.Value(0)).current;
 // 還沒問到手機的設定之前，先當作要減少動態效果。
 const still=useRef(true);
 useEffect(()=>{
   let on=true;
   AccessibilityInfo.isReduceMotionEnabled().catch(()=>true).then(reduced=>{
     if(!on)return;
     still.current=reduced;
     if(reduced)words.setValue(1);
     else Animated.timing(words,{toValue:1,duration:250,useNativeDriver:true}).start();
   });
   // 出錯時這一層會直接拿掉。就算圖示一直沒畫出來，也要收起系統開場，才看得到說明。
   return ()=>{on=false;reveal()};
 },[]);
 useEffect(()=>{
   if(!ready){
     // 圖片若一直沒畫出來，也不能讓系統開場停在那裡。
     const id=setTimeout(()=>{setSlow(true);reveal()},4000);
     return ()=>clearTimeout(id);
   }
   reveal();
   if(still.current)setGone(true);
   else Animated.timing(layer,{toValue:0,duration:200,useNativeDriver:true}).start(()=>setGone(true));
 },[ready]);
 if(gone)return null;
 return <Animated.View testID="startup-state" style={[s.cover,dark&&s.night,{opacity:layer}]} pointerEvents={ready?'none':'auto'}
    accessible={!ready} accessibilityElementsHidden={ready} importantForAccessibility={ready?'no-hide-descendants':'yes'}
    accessibilityRole="progressbar" accessibilityLiveRegion="polite" accessibilityLabel={t('正在開啟本機記事')}>
   <Image source={require('../assets/opening.png')} fadeDuration={0} onLoadEnd={reveal} style={s.icon}/>
   <Animated.View style={[s.words,{opacity:words}]}>
     <Text maxFontSizeMultiplier={1.5} style={[s.brand,dark&&s.pale]}>noteonce<Text style={s.dot}>.</Text></Text>
     <Text maxFontSizeMultiplier={1.5} style={[s.line,dark&&s.pale]}>{slow?t('正在開啟本機記事…'):t('一天一頁')}</Text>
   </Animated.View>
 </Animated.View>
}
const s=StyleSheet.create({
 // 蓋滿整個螢幕，包含狀態列與底部，正中央才會和系統開場相同。文字不佔位置，圖示不會被往上推。
 cover:{position:'absolute',top:0,left:0,right:0,bottom:0,alignItems:'center',justifyContent:'center',backgroundColor:'#eef3e9'},
 night:{backgroundColor:'#152320'},
 // 寬度和 app.json 的 imageWidth 相同。原圖是滿版方形，兩端的系統開場都不裁圓角。
 icon:{width:92,height:92},
 words:{position:'absolute',top:'50%',left:0,right:0,marginTop:64,paddingHorizontal:24,alignItems:'center'},
 brand:{fontFamily:Platform.OS==='ios'?'Georgia':'serif',fontSize:25,fontWeight:'700',letterSpacing:-1,color:'#164331'},
 dot:{color:'#87ac56'},
 line:{fontSize:15,marginTop:6,textAlign:'center',color:'#365a48'},
 pale:{color:'#d9eadd'}
});
