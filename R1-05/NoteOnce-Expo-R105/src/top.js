// 測試外殼的頂列與說明。首發版由 core_profile.py 換成 core/top.js，兩份的匯出名稱必須相同。
import React from 'react';
import {Pressable,StyleSheet,View,Text} from 'react-native';
export const follow=false;
export const words={
 opening:'正在開啟測試庫',
 ready:'虛構資料 · 獨立測試庫',
 help:['v1.1.0-dev.1 實機驗收','只用虛構資料。每支手機各自儲存。\n\n1　先新增兩筆虛構記事，再至設定 → 驗收工具，按模擬寫入失敗，用注音輸入「記得寄文件」，選字後按 ＋。切換 App、鎖屏再返回，確認草稿還在。重試只按一次，成功按鈕即消失。\n\n2　到資料與備份匯出 JSON，存到手機本機。加一筆「只在本機」後選回檔案、預覽並取代。請勿選雲端或傳給他人，檔案上限 16 MiB。\n\n3　按「核對」抄下資料碼。確認無草稿後，完整關閉此測試 App，再重新開啟並比對。'],
 review:r=>['v1.1.0-dev.1 本機核對','啟動碼 '+r.launch+'　回到前景 '+r.resumed+' 次\n已存 '+r.count+' 筆，'+r.rules+' 條規則\n資料碼 '+r.hash.slice(0,16)+'\n\n'+(r.draft?'還有草稿，請勿關閉。':'資料碼只涵蓋已存內容和設定。')+'\n完整關閉此測試 App 再開啟後，核對同一份資料的筆數、原文及資料碼。'],
};
export function Top({busy,checking,error,loaded,status,launch,help,review,reopen,reload}){
 const wait=busy||checking;
 return <View style={s.top}>
    <View style={s.heading}>
     <Text style={s.small} numberOfLines={1}>1.1 dev　{launch}</Text>
     <Text style={s.title} numberOfLines={1}>{busy?'正在核對檔案':checking?'正在核對摘要':status}</Text>
    </View>
    <Pressable accessibilityRole="button" onPress={help} disabled={wait} style={s.button}>
     <Text maxFontSizeMultiplier={1.25} style={s.action}>說明</Text>
    </Pressable>
    <Pressable accessibilityRole="button" onPress={review} disabled={wait||error||!loaded} style={s.button}>
     <Text maxFontSizeMultiplier={1.25} style={s.action}>核對</Text>
    </Pressable>
    <Pressable accessibilityRole="button" disabled={wait||(!error&&!loaded)} onPress={error?reload:reopen}
       style={[s.button,s.reopen,(wait||(!error&&!loaded))&&s.dim]}>
     <Text maxFontSizeMultiplier={1.25} style={s.action}>{error?'重新載入':'重開記事'}</Text>
    </Pressable>
   </View>
}
const s=StyleSheet.create({
 top:{flexDirection:'row',alignItems:'center',paddingHorizontal:9,paddingVertical:5,borderBottomWidth:StyleSheet.hairlineWidth,borderColor:'#bbcdbd'},
 heading:{flex:1,paddingLeft:3},small:{color:'#54725d',fontSize:10,fontWeight:'700',letterSpacing:1},
 title:{color:'#164331',fontSize:14,fontWeight:'600',marginTop:3},
 button:{minHeight:44,justifyContent:'center',alignItems:'center',paddingHorizontal:8},
 action:{color:'#1b583c',fontSize:15,fontWeight:'600'},reopen:{backgroundColor:'#dae8d5',borderRadius:13},dim:{opacity:.5}
});
