// 首發版的頂列。平常不出現，只有記事頁沒有回應或連不上自己的儲存空間時，才提供「重新載入」這條出路。
import React from 'react';
import {Pressable,StyleSheet,View,Text} from 'react-native';
import {t} from './language';
export const follow=true;
export const words={opening:'',ready:'',help:[],review:()=>[]};
export function Top({busy,checking,error,stuck,reload}){
 if(!error&&!stuck)return null;
 return <View style={s.top}>
    <Text style={s.title} accessibilityLiveRegion="polite">{error?t('記事頁沒有回應'):t('讀不到記事時，可以重新載入')}</Text>
    <Pressable accessibilityRole="button" disabled={busy||checking} onPress={reload} style={[s.button,(busy||checking)&&s.dim]}>
     <Text maxFontSizeMultiplier={1.5} style={s.action}>{t('重新載入')}</Text>
    </Pressable>
   </View>
}
const s=StyleSheet.create({
 top:{flexDirection:'row',alignItems:'center',paddingHorizontal:12,paddingVertical:5,backgroundColor:'#eef3e9',
   borderBottomWidth:StyleSheet.hairlineWidth,borderColor:'#bbcdbd'},
 title:{flex:1,color:'#164331',fontSize:15,fontWeight:'600'},
 button:{minHeight:44,justifyContent:'center',alignItems:'center',paddingHorizontal:12,backgroundColor:'#dae8d5',borderRadius:13},
 action:{color:'#1b583c',fontSize:15,fontWeight:'600'},dim:{opacity:.5}
});
