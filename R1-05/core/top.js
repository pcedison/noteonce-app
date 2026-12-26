// 首發版的頂列。平常不出現，只有記事頁沒有回應或連不上自己的儲存空間時，才提供「重新載入」這條出路。
import React from 'react';
import {Pressable,StyleSheet,View,Text} from 'react-native';
import {t} from './language';
export const follow=true;
export const words={opening:'',ready:'',help:[],review:()=>[]};
export function Top({busy,checking,error,stuck,reload,dark}){
 if(!error&&!stuck)return null;
 return <View style={[s.top,dark&&s.night]}>
    <Text style={[s.title,dark&&s.pale]} accessibilityLiveRegion="polite">{error?t('記事頁沒有回應'):t('讀不到記事時，可以重新載入')}</Text>
    <Pressable accessibilityRole="button" disabled={busy||checking} onPress={reload} style={[s.button,dark&&s.buttonNight,(busy||checking)&&s.dim]}>
     <Text maxFontSizeMultiplier={1.5} style={[s.action,dark&&s.actionNight]}>{t('重新載入')}</Text>
    </Pressable>
   </View>
}
const s=StyleSheet.create({
 top:{flexDirection:'row',alignItems:'center',paddingHorizontal:12,paddingVertical:5,backgroundColor:'#edf2fc',
   borderBottomWidth:StyleSheet.hairlineWidth,borderColor:'#b7c5e6'},
 title:{flex:1,color:'#1a2a63',fontSize:15,fontWeight:'600'},
 button:{minHeight:44,justifyContent:'center',alignItems:'center',paddingHorizontal:12,backgroundColor:'#dbe4f6',borderRadius:13},
 action:{color:'#2d4aa8',fontSize:15,fontWeight:'600'},dim:{opacity:.5},
 night:{backgroundColor:'#181f3b',borderColor:'#2c365c'},pale:{color:'#dde5ff'},buttonNight:{backgroundColor:'#263157'},actionNight:{color:'#93cbff'}
});
