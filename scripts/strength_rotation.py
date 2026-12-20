"""徒手肌力輪替機制（2026-12-20 使用者要求）。

每週主課表與短課表安排不一樣的徒手肌力活動：
- 主課 A/B/C/D 四套輪替（下肢推、髖鉸鏈／臀、單腳穩定、核心、
  上肢推拉、足踝剛性各一至兩項，全部徒手，椅子／桌子／毛巾即可）。
- 短課 1–4 組輪替，且與當週主課錯開一組，避免同週動作重複。
- 以週一日期決定組合：相鄰週必不同，四週一循環。
- 2026-W52（2026-12-21 週一）起套用；之前的週次維持舊 A/B 格式，
  不改凍結的舊週次報告。
"""
from __future__ import annotations

from datetime import date

ROTATION_START_MONDAY = date(2026, 12, 21)  # 2026-W52

# 每項：(動作名稱, 建議量, YouTube 搜尋關鍵字)
MAIN_ROTATION: dict[str, list[tuple[str, str, str]]] = {
    "A": [
        ("分腿蹲 (Split Squat)", "3 組 × 6–8 下／邊 (強化單腿力量與平衡；膝蓋不適改扶牆減幅度)", "分腿蹲 Split Squat 教學"),
        ("單腳臀橋 (Single-Leg Glute Bridge)", "3 組 × 8–10 下／邊 (臀大肌單側輸出)", "單腳臀橋 Single Leg Glute Bridge 教學"),
        ("單腳硬舉 (Single Leg RDL)", "2 組 × 6–8 下／邊 (腳踝與髖關節穩定)", "單腳硬舉 Single Leg RDL 教學"),
        ("側棒式 (Side Plank)", "2 組 × 30–45 秒／邊 (核心抗側彎)", "側棒式 Side Plank 教學"),
        ("死蟲式 (Dead Bug)", "2 組 × 8–10 下／邊 (核心抗伸展)", "死蟲式 Dead Bug 教學"),
        ("伏地挺身 (Push-Up)", "3 組 × 8–12 下 (上肢推；太難改跪姿或扶桌)", "伏地挺身 Push Up 教學"),
        ("單腳提踵 (Single Calf Raise)", "3 組 × 10–12 下／邊 (小腿與跟腱剛性)", "單腳提踵 Single Calf Raise 教學"),
    ],
    "B": [
        ("保加利亞分腿蹲 (Bulgarian Split Squat)", "3 組 × 6–8 下／邊 (後腳放椅子；膝蓋不適減幅度)", "保加利亞分腿蹲 Bulgarian Split Squat 教學"),
        ("徒手羅馬尼亞硬舉 (Bodyweight RDL)", "3 組 × 10–12 下，下降 3 秒 (臀大肌與膕繩肌)", "羅馬尼亞硬舉 RDL 教學"),
        ("登階 (Step-Up)", "3 組 × 6–8 下／邊 (模仿跑步推蹬；用穩固椅子或階梯)", "登階 Step Up 教學"),
        ("熊爬肩觸 (Bear Crawl Shoulder Tap)", "2 組 × 8–10 下／邊 (核心抗旋轉)", "熊爬肩觸 Bear Crawl Shoulder Tap 教學"),
        ("鳥狗式 (Bird Dog)", "2 組 × 8 下／邊 (對側核心控制)", "鳥狗式 Bird Dog 教學"),
        ("桌下划船 (Table Row)", "3 組 × 8–12 下 (上肢拉；抓穩固桌緣，身體越斜越輕)", "桌下划船 Table Row 教學"),
        ("離心提踵 (Eccentric Calf Raise)", "3 組 × 8–12 下，下降 3 秒 (跟腱韌性)", "離心提踵 Eccentric Calf Raise 教學"),
    ],
    "C": [
        ("哥薩克深蹲 (Cossack Squat)", "2 組 × 6–8 下／邊 (內收肌與髖活動度；膝蓋不適減幅度)", "哥薩克深蹲 Cossack Squat 教學"),
        ("單腿臀推 (Single-Leg Hip Thrust)", "3 組 × 8–10 下／邊 (上背靠椅子，臀部推蹬)", "單腿臀推 Single Leg Hip Thrust 教學"),
        ("後跨步蹲 (Reverse Lunge)", "3 組 × 6–8 下／邊 (單腳穩定，對膝較友善)", "後跨步蹲 Reverse Lunge 教學"),
        ("側棒式轉體 (Side Plank Threading)", "2 組 × 8 下／邊 (動態抗側彎與旋轉控制)", "側棒式轉體 Side Plank Threading 教學"),
        ("空心身體保持 (Hollow Hold)", "3 組 × 20–30 秒 (核心抗伸展)", "空心身體 Hollow Hold 教學"),
        ("派克伏地挺身 (Pike Push-Up)", "3 組 × 6–10 下 (肩部推力，游泳划手輔助)", "派克伏地挺身 Pike Push Up 教學"),
        ("提踵彈跳 (Pogo Jump)", "3 組 × 15 秒 (腳踝彈性；膝蓋或跟腱不適改雙腳提踵)", "提踵彈跳 Pogo Jump 教學"),
    ],
    "D": [
        ("靠牆深蹲等長保持 (Wall Sit)", "3 組 × 30–45 秒 (股四頭等長耐力；膝蓋不適縮短時間)", "靠牆深蹲 Wall Sit 教學"),
        ("毛巾滑行腿彎舉 (Towel Leg Curl)", "3 組 × 8–10 下 (膕繩肌離心；腳跟踩毛巾在光滑地面滑行)", "滑行腿彎舉 Sliding Leg Curl 教學"),
        ("單腳站提膝平衡 (Single-Leg Knee Drive Hold)", "2 組 × 20–30 秒／邊 (跑姿單腳穩定)", "單腳平衡提膝 Single Leg Balance 教學"),
        ("哥本哈根側棒簡化版 (Copenhagen Plank)", "2 組 × 15–25 秒／邊 (內收肌與抗側彎；上腳放椅子)", "哥本哈根側棒 Copenhagen Plank 教學"),
        ("反向捲腹 (Reverse Crunch)", "2 組 × 10–12 下 (下腹與骨盆控制)", "反向捲腹 Reverse Crunch 教學"),
        ("趴姿 Y-T-W (Prone Y-T-W)", "2 組 × 每字母 6–8 下 (上背與肩胛穩定，游泳姿勢)", "趴姿 YTW Prone YTW 教學"),
        ("脛骨抬腳 (Tibialis Raise)", "3 組 × 12–15 下 (脛前肌，預防脛骨疼痛)", "脛骨抬腳 Tibialis Raise 教學"),
    ],
}

SHORT_ROTATION: dict[int, list[tuple[str, str, str]]] = {
    1: [
        ("死蟲式 (Dead Bug)", "2 組 × 8–10 下／邊 (核心抗伸展)", "死蟲式 Dead Bug 教學"),
        ("側棒式 (Side Plank)", "2 組 × 30 秒／邊 (核心抗側彎)", "側棒式 Side Plank 教學"),
        ("鳥狗式 (Bird Dog)", "2 組 × 8 下／邊 (對側核心控制)", "鳥狗式 Bird Dog 教學"),
        ("臀橋行走 (Glute Bridge March)", "2 組 × 8 下／邊 (臀部與骨盆穩定)", "臀橋行走 Glute Bridge March 教學"),
        ("單腳提踵 (Single Calf Raise)", "2 組 × 12–15 下／邊 (足踝推蹬剛性)", "單腳提踵 Single Calf Raise 教學"),
    ],
    2: [
        ("熊爬肩觸 (Bear Crawl Shoulder Tap)", "2 組 × 8 下／邊 (核心抗旋轉)", "熊爬肩觸 Bear Crawl Shoulder Tap 教學"),
        ("側棒式抬腿 (Side Plank Leg Lift)", "2 組 × 8 下／邊 (臀中肌與抗側彎)", "側棒式抬腿 Side Plank Leg Lift 教學"),
        ("單腳硬舉靜態保持 (Single Leg RDL Hold)", "2 組 × 20 秒／邊 (髖踝穩定)", "單腳硬舉 Single Leg RDL 教學"),
        ("牆壁天使 (Wall Angel)", "2 組 × 10 下 (肩胛活動度與姿勢)", "牆壁天使 Wall Angel 教學"),
        ("脛骨抬腳 (Tibialis Raise)", "2 組 × 12–15 下 (脛前肌)", "脛骨抬腳 Tibialis Raise 教學"),
    ],
    3: [
        ("空心身體保持 (Hollow Hold)", "2 組 × 20 秒 (核心抗伸展)", "空心身體 Hollow Hold 教學"),
        ("哥本哈根側棒簡化版 (Copenhagen Plank)", "2 組 × 15 秒／邊 (內收肌)", "哥本哈根側棒 Copenhagen Plank 教學"),
        ("單腳站傳水瓶 (Single-Leg Bottle Pass)", "2 組 × 30 秒／邊 (足踝與髖穩定)", "單腳平衡 Single Leg Balance 教學"),
        ("提踵等長保持 (Calf Raise Hold)", "2 組 × 30 秒 (跟腱等長負荷)", "提踵等長保持 Calf Raise Hold 教學"),
        ("趴姿游泳式 (Prone Swimmer)", "2 組 × 8 下 (上背與肩穩定)", "趴姿游泳式 Prone Swimmer 教學"),
    ],
    4: [
        ("側向跨步蹲 (Lateral Lunge)", "2 組 × 6 下／邊 (額狀面下肢；膝蓋不適減幅度)", "側向跨步蹲 Lateral Lunge 教學"),
        ("單腳臀橋 (Single-Leg Glute Bridge)", "2 組 × 8 下／邊 (臀部單側)", "單腳臀橋 Single Leg Glute Bridge 教學"),
        ("側棒式轉體 (Side Plank Threading)", "2 組 × 6 下／邊 (動態核心)", "側棒式轉體 Side Plank Threading 教學"),
        ("腳跟走路 (Heel Walk)", "2 組 × 20 步 (脛前肌與足踝控制)", "腳跟走路 Heel Walk 教學"),
        ("門框胸伸展＋肩胛後收 (Doorway Stretch)", "2 組 × 30 秒 (胸椎與肩姿勢)", "門框胸伸展 Doorway Chest Stretch 教學"),
    ],
}

FOOT_PRACTICE = (
    "**跑步／肌力日 3 分鐘足部練習：** 赤腳單腳站約 15 度斜面（木板或厚書），"
    "大拇趾朝下坡、身體側向斜面，雙手來回傳遞裝滿水的水瓶 3 分鐘；"
    "變容易後改拋接或更重壺鈴。"
)

KNEE_NOTE = (
    "**膝蓋警訊減量：** 膝蓋會酸時，下肢推類動作（蹲、跨步、登階、彈跳）"
    "減至 2 組、縮小幅度或改等長保持（靠牆深蹲／提踵保持）；"
    "出現尖銳疼痛立即停止該動作，錯過的時段不要補做兩次。"
)


def rotation_for_week(monday: date) -> tuple[str, int] | None:
    """回傳 (主課代號 A–D, 短課組號 1–4)；輪替起始週之前回傳 None（舊格式）。"""
    if monday < ROTATION_START_MONDAY:
        return None
    week_index = (monday - ROTATION_START_MONDAY).days // 7
    main_variant = "ABCD"[week_index % 4]
    # 短課與主課錯開一組，避免同週核心動作重複
    short_variant = (week_index + 1) % 4 + 1
    return main_variant, short_variant


def main_rows(variant: str) -> list[tuple[str, str, str]]:
    return MAIN_ROTATION[variant]


def short_rows(variant: int) -> list[tuple[str, str, str]]:
    return SHORT_ROTATION[variant]
