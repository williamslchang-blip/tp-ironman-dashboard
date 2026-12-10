'use strict';
// 賽事模板稽核測試：Challenge Taiwan 226／51.5 等高線處理、蘭卡威 2026 新路線、
// 各模板 data_note 標註。2026-12-10 新增（賽事資料稽核更新）。
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const root = path.resolve(__dirname, '..');

const weatherJson = {
  daily: {
    temperature_2m_max: [29], temperature_2m_min: [24], apparent_temperature_max: [31],
    wind_speed_10m_max: [20], wind_gusts_10m_max: [28], wind_direction_10m_dominant: [45],
    precipitation_probability_max: [10],
  },
  hourly: { relative_humidity_2m: Array(24).fill(80) },
};
const fetchStub = async () => ({ ok: true, json: async () => weatherJson });

async function loadEngine() {
  const src = fs.readFileSync(path.join(root, 'docs/predictor/engine.js'), 'utf8')
    + '\n;globalThis.__TEST__ = { KNOWN_COURSE_TEMPLATES, analyzeCourseClient };';
  const ctx = vm.createContext({ console, fetch: fetchStub });
  vm.runInContext(src, ctx);
  return ctx.__TEST__;
}

function maxKm(profile) { return Math.max(...profile.map(p => p.km)); }

(async () => {
  const { KNOWN_COURSE_TEMPLATES, analyzeCourseClient } = await loadEngine();

  // 1. CT 226：等高線為 113 複製兩圈，總爬升為 113 兩倍。
  const ct226 = await analyzeCourseClient('https://www.challenge-taiwan.com/226', '2027-04-24');
  assert.equal(ct226.course_id, 'ct_taitung');
  assert.equal(ct226.bike_km, 180.0);
  assert.equal(ct226.run_km, 42.2);
  assert.equal(ct226.bike_elevation_m, 960, 'CT 226 單車總爬升應為 113 的兩倍 (2x480)');
  assert.equal(ct226.run_elevation_m, 190, 'CT 226 跑步總爬升應為 113 的兩倍 (2x95)');
  assert.equal(ct226.bike_profile.length, 15, '113 單車剖面 8 點 → 兩圈 7+8=15 點');
  assert.equal(maxKm(ct226.bike_profile), 180);
  assert.equal(ct226.bike_profile[0].km, 0);
  assert.equal(ct226.bike_profile[ct226.bike_profile.length - 1].km, 180);
  assert.equal(ct226.bike_profile[ct226.bike_profile.length - 1].marker, 'T2');
  assert.equal(ct226.run_profile.length, 13, '113 跑步剖面 7 點 → 兩圈 6+7=13 點');
  assert.equal(maxKm(ct226.run_profile), 42.2);
  assert.equal(ct226.run_profile[ct226.run_profile.length - 1].marker, '🏁');
  assert.ok(ct226.name.includes('兩圈'), 'CT 226 名稱應標示為 113 兩圈');
  assert.ok(!ct226.name.includes('等高線為 113 賽道估計值'), 'CT 226 不再是未經查證的估計值');

  // 2. CT 113：剖面與總數維持原模板。
  const ct113 = await analyzeCourseClient('https://www.challenge-taiwan.com/113', '2027-04-24');
  assert.equal(ct113.bike_elevation_m, 480);
  assert.equal(ct113.run_elevation_m, 95);
  assert.equal(ct113.bike_profile.length, 8);
  assert.equal(maxKm(ct113.bike_profile), 90);

  // 3. CT 51.5：剖面取 113 前 40km／前 10km，終點標示為估計。
  const ct515 = await analyzeCourseClient('https://www.challenge-taiwan.com/51.5', '2027-04-25');
  assert.equal(ct515.bike_km, 40.0);
  assert.equal(ct515.run_km, 10.0);
  assert.equal(ct515.bike_elevation_m, 210);
  assert.equal(maxKm(ct515.bike_profile), 40);
  assert.equal(maxKm(ct515.run_profile), 10);
  assert.ok(ct515.bike_profile[ct515.bike_profile.length - 1].label.includes('估計'));
  assert.ok(ct515.name.includes('估計值'), 'CT 51.5 名稱應標示等高線為估計值');

  // 4. 蘭卡威：2026 新路線，Datai 舊描述已清除。
  const lk = await analyzeCourseClient('https://www.ironman.com/races/im-malaysia', '2027-11-20');
  assert.equal(lk.bike_elevation_m, 1761, '蘭卡威單車總爬升應為賽事總監說法約 1,761m');
  assert.ok(lk.name.includes('2026 新路線'));
  assert.ok(lk.course_details.bike_summary.includes('Teluk Baru'));
  assert.ok(!lk.course_details.bike_summary.includes('兩度翻越'), '蘭卡威單車摘要不應再寫兩度翻越 Datai');
  assert.ok(lk.course_details.run_summary.includes('Pelangi Beach Resort'));
  assert.ok(lk.data_note.includes('969m'), 'data_note 應註明官方頁 969m 疑為誤植');
  assert.ok(lk.data_note.includes('2027-11-20'));

  // 5. 澎湖與墾丁：數字未動，但皆有稽核註記。
  const ph = KNOWN_COURSE_TEMPLATES.penghu;
  assert.equal(ph.bike_elevation_m, 820, '澎湖單車爬升官方未公布，不以第三方數字改寫');
  assert.ok(ph.data_note.includes('2027-04-11'));
  assert.ok(ph.data_note.includes('1,128'));
  const kt = KNOWN_COURSE_TEMPLATES.kenting;
  assert.equal(kt.bike_elevation_m, 641, '墾丁單車爬升官方未公布，不以第三方數字改寫');
  assert.ok(kt.data_note.includes('2026'));

  console.log('predictor course templates: all assertions passed');
})().catch((e) => { console.error(e); process.exitCode = 1; });
