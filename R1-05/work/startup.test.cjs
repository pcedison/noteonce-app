const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

for (const [name, html] of [
  ['desktop', fs.readFileSync(path.join(__dirname,'../index.html'),'utf8')],
  ['device', require('../NoteOnce-Expo-R105/src/r105.json').html],
]) {
  test(name+' initial paint never presents a sample day as the current library',()=>{
    const text = id => {
      const match = html.match(new RegExp('id="'+id+'"[^>]*>([^<]*)<'));
      assert.ok(match, 'missing initial label '+id);
      return match[1];
    };
    assert.equal(text('dBig'),'載入中…');
    assert.equal(text('dWeek'),'');
    for (const id of ['yearChipText','zYearText','zMonthText','mYearText','mLabel']) {
      assert.equal(text(id),id.toLowerCase().includes('year')?'選擇年份':'選擇月份');
    }
  });
}
