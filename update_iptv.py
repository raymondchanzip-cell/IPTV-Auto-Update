import re
import urllib.request
from pathlib import Path

# IPTV 公開來源
SOURCES = {
    "中国大陆": "https://iptv-org.github.io/iptv/countries/cn.m3u",
    "香港": "https://iptv-org.github.io/iptv/countries/hk.m3u",
    "澳門": "https://iptv-org.github.io/iptv/countries/mo.m3u",
    "台灣": "https://iptv-org.github.io/iptv/countries/tw.m3u",
    "美國": "https://iptv-org.github.io/iptv/countries/us.m3u",
}

HK_EXTRA_SOURCE = "https://raw.githubusercontent.com/ineed2underfit/hk-iptv/main/hk_live.m3u"

# 台灣聚合來源（judy-gotv 自動更新，繁體名，兩份互為備用線）
# 及港澳台聚合來源（suxuang，簡體名，只抽白名單頻道作備用線）
CN_EXTRA_SOURCES = [
    "https://raw.githubusercontent.com/best-fan/iptv-sources/main/cn_all_status.m3u8",
    "https://raw.githubusercontent.com/CCSH/IPTV/main/live_lite.m3u",
]

EXTRA_SOURCES = [
    "https://raw.githubusercontent.com/lem85930/LiteTV/main/live.m3u",
    "https://raw.githubusercontent.com/a97083435/tang/main/tvbox/taiwan.m3u",
    "https://raw.githubusercontent.com/suxuang/myIPTV/main/ipv4.m3u",
]

# Carson 實測整體不通的代理域名，一律剔除
BLOCKED_HOSTS = (
    "caonizuzong.cc.cd", "clawcloud.goiptv.de5.net", "seb.sason.top",
    "epg.pw", "4gtv.cnlive.club",
)

OUTPUT = Path("IPTV.m3u")

# 固定保留的頻道線路：即使上游來源日後移除，自動更新時仍會寫入播放列表。
PINNED_CHANNELS = [
    ("香港", "ViuTV", "ViuTV.hk", [
        "http://128.14.206.166/pull-f5.flive.douyincdn.com/live/viu.flv",
        "https://10.fast.hidns.vip/163189/viu/",
        "https://cdn.hkdtmb.com/hls/99/index.m3u8",
        "http://61.238.6.49:8000/bysid/99.m3u8",
    ]),
    ("香港", "Now新聞台", "NowNews.hk", [
        "http://cdn5.163189.xyz/163189/now",
    ]),
    ("香港", "翡翠台", "Jade.hk", [
        "http://128.14.206.166/pull-f5.flive.douyincdn.com/live/jade.flv",
    ]),
    ("香港", "翡翠台北美版", "JadeNA.hk", [
        "http://php.jdshipin.com:8880/TVOD/iptv.php?id=j1",
    ]),
    ("香港", "TVB Plus", "TVBPlus.hk", [
        "http://128.14.206.166/pull-f5.flive.douyincdn.com/live/tvbp.flv",
    ]),
    ("香港", "無線新聞台", "TVBNews.hk", [
        "http://128.14.206.166/pull-f5.flive.douyincdn.com/live/wxxw.flv",
        "https://h5cdn3.kylintv.tv/live/tvbnews_iphone.m3u8",
    ]),
    ("香港", "HOY TV", "HOYTV.hk", [
        "http://media.fantv.hk/m3u8/archive/channel2_stream1.m3u8",
    ]),
    ("台灣", "民視", "FTV.tw", [
        "http://211.72.174.95:8115/0.ts",
        "http://37.27.111.214:8080/live/6/hls.m3u8",
        "http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv002",
    ]),
    ("台灣", "中天新聞台", "CTiNews.tw", [
        "http://128.14.206.166/pull-f5.flive.douyincdn.com/live/ztxw.flv",
    ]),
    # 2026-12-16 台灣審批替換線（雲端 ffprobe 解碼通過，身份按來源標籤）
    ("台灣", "東森新聞台", "東森新聞台", ["http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv152"]),
    ("台灣", "非凡新聞台", "非凡新聞台", ["http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv010"]),
    ("台灣", "寰宇新聞台", "寰宇新聞台", ["http://ezc.xtvantsc.xyz/litv.php?id=litv-longturn14"]),
    ("台灣", "中視新聞台", "中視新聞台", ["http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv074"]),
    ("台灣", "民視第一台", "民視第一台", ["http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv003"]),
    ("台灣", "民視台灣台", "民視台灣台", ["http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv001"]),
    ("台灣", "中視", "中視", ["http://37.27.111.214:8080/live/7/hls.m3u8", "http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv040"]),
    ("台灣", "華視", "華視", ["http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv041"]),
    ("台灣", "華視新聞資訊台", "華視新聞資訊台", ["http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv052"]),
    ("台灣", "公共電視台", "公共電視台", ["http://211.72.174.95:8116/0.ts"]),
    ("台灣", "東森電影台", "東森電影台", ["https://hrtv.118138.xyz/hr/5Lic5qOu55S15b2x.m3u8", "http://45.192.97.170:8880/play/153417.m3u8"]),
    ("台灣", "東森洋片台", "東森洋片台", ["https://hrtv.118138.xyz/hr/5Lic5qOu5rSL54mH.m3u8", "http://45.192.97.170:8880/play/153416.m3u8"]),
    ("台灣", "中天娛樂台", "中天娛樂台", ["http://61.221.215.25:8800/hls/47/index.m3u8"]),
    ("台灣", "HBO", "HBO", ["http://31.43.191.125:8080/restream/restream/34571"]),
    # 2026-12-16 八大/三立替換（Carson 回報全看不到；雲端解碼+抓幀核實 logo）
    ("台灣", "八大綜合台", "八大綜合台", ["https://hrtv.118138.xyz/hr/5YWr5aSn57u85ZCI.m3u8", "http://45.192.97.170:8880/play/153434.m3u8"]),
    ("台灣", "八大娛樂台", "八大娛樂台", ["https://hrtv.118138.xyz/hr/5YWr5aSn5aix5LmQ.m3u8"]),
    ("台灣", "三立綜合台", "三立綜合台", ["https://hrtv.118138.xyz/hr/5LiJ56uL57u85ZCI.m3u8"]),
    # 2026-12-31 湖南卫视替換（舊線全刪；無真4K公開線，主線實測1080p logo核實）
    ("中国大陆", "湖南卫视 (1080p)", "HunanTV.cn", ["http://hlsal-ldvt.qing.mgtv.com/nn_live/nn_x64/dWlwPTEyNy4wLjAuMSZ1aWQ9cWluZy1jbXMmbm5fdGltZXpvbmU9OCZjZG5leF9pZD1hbF9obHNfbGR2dCZ1dWlkPTliODY4NmU5ZTM2YzYwMmMmZT02OTE0NjA0JnY9MSZpZD1ITldTWkdTVCZzPTcwN2RiYTc2YzJjNmJmMTQ4MmUyZGYzOWU2NWM3YWFi/HNWSZGST.m3u8", "http://192.151.150.154/live/hnws4k.m3u8", "http://107.150.60.122/live/hnwshd.m3u8"]),
    # 2026-12-31 五衛視替換（舊線全刪；無真4K公開線，實測1080p logo核實）
    ("中国大陆", "江苏卫视 (1080p)", "江苏卫视", ["http://74.91.26.218:82/live/jswshd.m3u8", "http://63.141.230.178:82/gslb/zbdq5.m3u8?id=jswshd", "http://218.104.239.114:9901/tsfile/live/0127_1.m3u8?key=txiptv&playlive=1&authid=0"]),
    ("中国大陆", "东方卫视 (1080p)", "东方卫视", ["http://74.91.26.218:82/live/dfwshd.m3u8", "http://63.141.230.178:82/gslb/zbdq5.m3u8?id=dfwshd", "http://204.12.221.218:8181/3m1080p/dfwshd.m3u8"]),
    ("中国大陆", "浙江卫视 (1080p)", "浙江卫视", ["http://74.91.26.218:82/live/zjwshd.m3u8", "http://63.141.230.178:82/gslb/zbdq5.m3u8?id=zjwshd", "http://ali-xwl.cztv.com/live/channel011080Plxw.m3u8"]),
    ("中国大陆", "北京卫视 (1080p)", "北京卫视", ["http://63.141.230.178:82/gslb/zbdq5.m3u8?id=bjwshd", "http://204.12.221.218:8181/3m1080p/bjwshd.m3u8", "http://107.150.60.122/live/bjwshd.m3u8"]),
    ("中国大陆", "四川卫视 (1080p)", "四川卫视", ["http://60.187.244.18:9901/tsfile/live/0123_1.m3u8?key=txiptv&playlive=1&authid=0", "http://192.151.150.154/live/scwshd.m3u8", "http://107.150.60.122/live/scws4k.m3u8"]),
    ("澳門", "澳視澳門台", "TDMOuMun.mo", ["https://cdn.qd.je/163189/asam"]),
    ("澳門", "澳門綜藝頻道", "TDMEntertainment.mo", ["https://cdn.qd.je/163189/amzy"]),
    ("澳門", "澳門體育頻道", "TDMSports.mo", ["https://cdn.qd.je/163189/amty"]),
    ("澳門", "澳門衛星頻道", "TDMMacauSatellite.mo", ["https://cdn.qd.je/163189/as"]),
    ("澳門", "澳門蓮花衛視", "LotusTV.mo", ["https://cdn.qd.je/163189/amlh"]),
]

# Carson 實測不能看／沒聲音的線路，自動更新時一律剔除。
BLOCKED_URLS = {
    "http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv039",
    # 2026-12-16 八大/三立死線（Carson 看不到+雲端失敗）
    "http://61.221.215.25:8800/hls/55/index.m3u8",
    "https://smt.858.qzz.io/Smart.php?id=badafirst",
    "http://61.221.215.25:8800/hls/56/index.m3u8",
    "http://iptv12k.com:35461/live/8032022060101/452381/1283.m3u8",
    "http://61.221.215.25:8800/hls/39/index.m3u8",
    "https://smt.858.qzz.io/Smart.php?id=badadrama",
    "https://cdn.iptv8k.top/dl/jrys.php?id=269&time=20240926215313&ip=111.229.253.40",
    "http://iptv12k.com:35461/live/8032022060101/452381/1286.m3u8",
    "https://raw.githubusercontent.com/ChiSheng9/iptv/master/TV32.m3u8",
    "https://cdn.iptv8k.top/dl/jrys.php?id=273&time=20240926215313&ip=111.229.253.40",
    "https://hrtv.118138.xyz/hr/5LiJ56uL5paw6Ze7.m3u8",
    # 2026-12-16 台灣審批：404/連不上/超時死線刪除（403 官方線保留）
    "https://tv.iill.top/litv/4gtv-4gtv003",
    "https://tv.iill.top/litv/4gtv-4gtv001",
    "https://hrtv.118138.xyz/hr/5rCR6KeG5Y-w5rm-.m3u8",
    "http://iptv12k.com:35461/live/test167/12345/1290.m3u8",
    "https://live.wcetv.com/hls/master-ttvnews.m3u8",
    "https://smt.858.qzz.io/Smart.php?id=ttvnews_twn",
    "http://iptv12k.com:35461/live/8032022060101/452381/1291.m3u8",
    "http://litv.zapi.us.kg/?id=4gtv-4gtv064",
    "http://31.43.191.125:8080/restream/restream/34896",
    "https://tv.iill.top/litv/4gtv-4gtv041",
    "http://31.43.191.125:8080/restream/restream/34886",
    "http://37.27.111.214:8080/live/8/hls.m3u8",
    "https://tv.iill.top/litv/4gtv-4gtv052",
    "http://iptv12k.com:35461/live/8032022060101/452381/1289.m3u8",
    "http://iptv12k.com:35461/live/test167/12345/1289.m3u8",
    "https://smt.858.qzz.io/Smart.php?id=ctv2_twn",
    "http://111.59.139.85:11888/tsfile/live/1222_1.m3u8?key=txiptv",
    "https://h5cul1yar48um3t.wcetv.com/hls/hakkatv.m3u8",
    "http://125.227.210.55:1004/VideoInput/play.ts",
    "https://smt.858.qzz.io/Smart.php?id=ettvzhonghe",
    "http://live4play.uk/livehttpplay?channel_id=20104",
    "https://smt.858.qzz.io/Smart.php?id=ettvmovie",
    "http://mytv.cdn.com.mp/live/dsdy/stream.m3u8",
    "http://live4play.uk/livehttpplay?channel_id=20077",
    "http://111.59.139.85:11888/tsfile/live/1217_1.m3u8?key=txiptv",
    "https://smt.858.qzz.io/Smart.php?id=ettvwestern",
    "http://live4play.uk/livehttpplay?channel_id=20080",
    "https://smt.858.qzz.io/Smart.php?id=ettvdrama",
    "http://live4play.uk/livehttpplay?channel_id=20072",
    "https://smt.858.qzz.io/Smart.php?id=ettvnews",
    "https://tv.iill.top/litv/4gtv-4gtv153",
    "http://live4play.uk/livehttpplay?channel_id=20078",
    "http://iptv12k.com:35461/live/test167/12345/1282.m3u8",
    "http://iptv12k.com:35461/live/8032022060101/452381/1282.m3u8",
    "http://iptv12k.com:35461/live/test167/12345/1283.m3u8",
    "http://iptv12k.com:35461/live/test167/12345/1284.m3u8",
    "http://iptv12k.com:35461/live/8032022060101/452381/1284.m3u8",
    "http://iptv12k.com:35461/live/8032022060101/452381/1281.m3u8",
    "http://iptv12k.com:35461/live/test167/12345/1281.m3u8",
    "http://31.43.191.125:8080/restream/restream/34806",
    "http://iptv12k.com:35461/live/test167/12345/1286.m3u8",
    "http://live4play.uk/livehttpplay?channel_id=20100",
    "http://31.43.191.125:8080/restream/restream/34805",
    "http://23.237.10.66:16372",
    "https://smt.858.qzz.io/Smart.php?id=ctient",
    "https://gdfire2.67890123.cn:8088/live/ztxw201.m3u8",
    "https://smt.858.qzz.io/Smart.php?id=tvbs_n",
    "https://smt.858.qzz.io/Smart.php?id=niandainews_twn",
    "http://198.16.100.186:8278/niandainews_twn/playlist.m3u8?tid=MBCB9184423891844238&ct=19249&tsum=ac0331d98099429b19c53fe6d20972ec",
    "https://smt.858.qzz.io/Smart.php?id=feifannews_twn",
    "http://125.227.210.55:1003/VideoInput/play.ts",
    "http://125.227.210.55:4050/VideoInput/play.ts",
    "http://125.227.210.55:1001/VideoInput/play.ts",
    "http://111.59.139.85:11888/tsfile/live/1220_1.m3u8?key=txiptv",
    "https://smt.858.qzz.io/Smart.php?id=huanyuxinwen_twn",
    "http://222.128.55.152:9080/live/hy.m3u8",
    "http://61.216.67.119:1935/TWHG/E1/chunklist_w705811302.m3u8",
    "https://bcovlive-a.akamaihd.net/rce33d845cb9e42dfa302c7ac345f7858/ap-northeast-1/6282251407001/playlist.m3u8",
    "https://d18dyiwu97wm6q.cloudfront.net/playlist2160p.m3u8",
    "https://hrtv.118138.xyz/hr/VklVVFY.m3u8",
    "http://103.172.187.30:12000/stream/mytv/null-1/master.m3u8",
    "http://r.jdshipin.com/qClQf",
    "http://r.jdshipin.com/qrfbg",
    "http://r.jdshipin.com/62WM7",
    "http://103.172.187.30:12000/stream/mytv/null-12/master.m3u8",
    "http://cdn6.163189.xyz/163189/fct4k",
    "http://r.jdshipin.com/CkuBd",
    "http://php.jdshipin.com/TVOD/iptv.php?id=wxxw",
    "http://r.jdshipin.com/ZQ4kN",
    "http://r.jdshipin.com/jUx8K",
    "http://php.jdshipin.com/TVOD/iptv.php?id=mzt2",
    "http://r.jdshipin.com/sFw4S",
    "http://php.jdshipin.com/TVOD/iptv.php?id=hoytv",
    "http://cdn.163189.xyz/live/hoy/stream.m3u8",
    "http://cdn.163189.xyz/163189/now",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=fct",
    "http://cdn5.163189.xyz/163189/hlfct",
    "https://live2.tensila.com/pearl-v-1.pearlfm/hls/live/mystream.m3u8",
    "https://liveopen.siliconweb.com/openTvLive/liveopen/playlist.m3u8",
    "http://uc6.i-cable.com/live_freedirect/opentvhd001_h.live/playlist.m3u8",
    "https://hoytv-live-stream.hoy.tv/ch78/index.m3u8",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=fct4",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=fct3",
    "http://r.jdshipin.com/n90gt",
    "http://r.jdshipin.com/GeWKr",
    "http://122.152.202.33/s/81a8a44f/index.m3u8?id=23",
    "https://hoytv-live-stream.hoy.tv/ch77/index.m3u8",
    "http://61.10.2.141/live_freedirect/freehd209_h.live/playlist.m3u8",
    "https://rthktv31-live.akamaized.net/hls/live/2036818/RTHKTV31/master.m3u8",
    "https://rthklive1-lh.akamaihd.net/i/rthk31_1@167495/index_2052_av-b.m3u8",
    "https://hrtv.118138.xyz/hr/5piO54-g5Y-w.m3u8",
    "https://live3.tdm.com.mo/ch2/ch2.live/playlist.m3u8",
    "https://live3.tdm.com.mo/ch5/info_ch5.live/playlist.m3u8",
    "https://petclub-samsungaus.amagi.tv/playlist.m3u8",
    "http://ezc.xtvantsc.xyz/litv.php?id=4gtv-4gtv110",
    "http://iptv12k.com:35461/live/8032022060101/452381/1290.m3u8",
    "https://tv.iill.top/4gtv/210",
    "http://37.27.111.214:8080/live/7/hls.m3u8",
    "http://iptv12k.com:35461/live/test167/12345/1291.m3u8",
    "https://pulltv1.wanfudaluye.com/live/tv1.m3u8",
    "https://tv.iill.top/4gtv/209",
    "https://raw.githubusercontent.com/ChiSheng9/iptv/master/TV12.m3u8",
    "rtmp://59.124.75.138:1935/sat/tv111",
    "http://31.43.191.125:8080/restream/restream/34862",
    "http://37.27.111.214:8080/live/6/hls.m3u8",
    "https://tv.iill.top/litv/4gtv-4gtv002",
    "http://iptv12k.com:35461/live/8032022060101/452381/5204.m3u8",
    "http://iptv12k.com:35461/live/test167/12345/5204.m3u8",
    "http://xtvantsc.xyz/litv_ts.php?id=4gtv-4gtv155",
    # ViuTV 原 4 條及 qd.je/cdn5 版 Carson 實測都看不了
    "http://php.jdshipin.com/TVOD/iptv.php?id=viutv",
    "http://r.jdshipin.com/vSJvl",
    "http://r.jdshipin.com/TcKr2",
    "http://php.jdshipin.com/TVOD/iptv.php?id=viutv2",
    "https://cdn.qd.je/163189/viu",
    "http://cdn5.163189.xyz/163189/viu",
}


def download(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8-sig", errors="replace")

def parse_playlist(content):
    lines = content.splitlines()
    entries = []
    info = None
    options = []

    for line in lines:
        line = line.strip()

        if line.startswith("#EXTINF:"):
            info = line
            options = []

        elif info and line.startswith("#"):
            options.append(line)

        elif info and line and not line.startswith("#"):
            entries.append((info, options.copy(), line))
            info = None
            options = []

    return entries

def channel_key(info, region):
    """Group different qualities and HK aliases under one channel."""
    match = re.search(r'tvg-id="([^"]+)"', info, re.IGNORECASE)
    ident = match.group(1).strip().lower().split("@", 1)[0] if match else ""
    raw_name = split_extinf(info)[2].strip()
    if region == "中国大陆":
        tvg_match0 = re.search(r'tvg-id="([^"@]+)', info, re.IGNORECASE)
        mapped0 = CN_NAME_MAP.get(tvg_match0.group(1)) if tvg_match0 else None
        canonical0 = cn_canonical(mapped0 or raw_name)
        if canonical0:
            return (region, canonical0)
    tvg_match = re.search(r'tvg-id="([^"@]+)', info, re.IGNORECASE)
    mapped = HK_TW_MO_NAME_MAP.get(tvg_match.group(1)) if tvg_match else None
    canonical = canonical_name(region, mapped or raw_name)
    if canonical:
        return (region, canonical)
    name = raw_name.casefold()
    name = re.sub(r"\s*\(備用\d+\)$", "", name)
    compact = re.sub(r"[\s_-]+", "", name)
    if region == "香港":
        if ident == "jade.hk" or compact in {"翡翠台", "jade", "翡翠台81", "tvb翡翠台", "tvb翡翠台1080p"}:
            return (region, "jade.hk")
        if ident == "viutv.hk" or compact in {"viutv", "viutv99", "viutv99台", "viutv99臺"}:
            return (region, "viutv.hk")
        if ident == "pearl.hk" or compact in {"明珠台", "pearl", "tvb明珠台"}:
            return (region, "pearl.hk")
    if ident:
        return (region, ident)
    return (region, compact)


def split_extinf(info):
    """Split EXTINF metadata from the channel name at the first unquoted comma.

    Attribute values such as http-user-agent may themselves contain commas;
    splitting on the first comma would corrupt the visible channel name.
    """
    in_quotes = False
    for index, char in enumerate(info):
        if char == '"':
            in_quotes = not in_quotes
        elif char == "," and not in_quotes:
            return info[:index], ",", info[index + 1:]
    return info, "", ""


def backup_info(info, index):
    """Suffix the visible channel name, not the stream URL or EXTINF metadata."""
    head, sep, name = split_extinf(info)
    if not sep:
        return info
    name = strip_backup_suffix(name)
    if index:
        name += f" (備用{index})"
    return head + sep + name


def set_region(info, region):
    if re.search(r'group-title="[^"]*"', info):
        return re.sub(r'group-title="[^"]*"', f'group-title="{region}"', info)
    # Keep the EXTINF duration immediately after the colon.
    return re.sub(r'^(#EXTINF:[^ ,]+)', rf'\1 group-title="{region}"', info, count=1)



# 中国大陆频道简体中文名（按 tvg-id 对照，拼音/英文名改简体中文）
CN_NAME_MAP = {'ABNChina.us': 'ABN中国', 'AndoTV.cn': 'Ando TV', 'AngelTV.in': '天使电视中文', 'AnhuiTV.cn': '安徽卫视', 'AnshunComprehensiveNewsChannel.cn': '安顺综合新闻频道', 'BaichengTV.cn': '白城电视台', 'BeijingSatelliteTV.cn': '北京卫视', 'BingtuanSatelliteTV.cn': '兵团卫视', 'BreadTV.cn': 'Bread TV', 'BRTVKakuChildrensChannel.cn': '北京卡酷少儿', 'CCTVPlus1.cn': 'CCTV+1', 'CCTVPlus2.cn': 'CCTV+2', 'CCTV1.cn': 'CCTV1综合', 'CCTV2.cn': 'CCTV2财经', 'CCTV3.cn': 'CCTV3综艺', 'CCTV4K.cn': 'CCTV4K超高清', 'CCTV5Plus.cn': 'CCTV5+体育赛事', 'CCTV6.cn': 'CCTV6电影', 'CCTV7.cn': 'CCTV7国防军事', 'CCTV8.cn': 'CCTV8电视剧', 'CCTV8K.cn': 'CCTV8K超高清', 'CCTV9.cn': 'CCTV9纪录', 'CCTV10.cn': 'CCTV10科教', 'CCTV11.cn': 'CCTV11戏曲', 'CCTV12.cn': 'CCTV12社会与法', 'CCTV13.cn': 'CCTV13新闻', 'CCTV14.cn': 'CCTV14少儿', 'CCTV15.cn': 'CCTV15音乐', 'CCTV16.cn': 'CCTV16奥林匹克', 'CCTV17.cn': 'CCTV17农业农村', 'CCTVBilliards.cn': 'CCTV台球', 'CCTVCultureofQuality.cn': 'CCTV文化精品', 'CCTVGolfTennis.cn': 'CCTV高尔夫·网球', 'CCTVHealth.cn': 'CCTV卫生健康', 'CCTVNostalgiaTheater.cn': 'CCTV怀旧剧场', 'CCTVStormFootball.cn': 'CCTV风云足球', 'CCTVStormMusic.cn': 'CCTV风云音乐', 'CCTVStormTheater.cn': 'CCTV风云剧场', 'CCTVTheFirstTheater.cn': 'CCTV第一剧场', 'CCTVWeaponTechnology.cn': 'CCTV兵器科技', 'CCTVWomensFashion.cn': 'CCTV女性时尚', 'CCTVWorldGeography.cn': 'CCTV世界地理', 'CETV1.cn': '中国教育电视台1', 'CETV2.cn': '中国教育电视台2', 'CETV3.cn': '中国教育电视台3', 'ChaozhouPublicChannel.cn': '潮州公共频道', 'CHCAction.cn': 'CHC动作电影', 'CHCHomeTheater.cn': 'CHC家庭影院', 'ChifengComprehensiveNewsChanel.cn': '赤峰综合新闻频道', 'ChinaWeatherChannel.cn': '中国气象频道', 'ChuxiongNewsChannel.cn': '楚雄新闻频道', 'ChuzhouNewsChannel.cn': '滁州新闻频道', 'ChuzhouPublicChannel.cn': '滁州公共频道', 'ChuzhouScienceEducationChannel.cn': '滁州科教频道', 'CNDFilmDiscoveryChannel.cn': 'CND电影发现频道', 'CNDFilmMiddleSchoolChannel.cn': 'CND电影中学频道', 'DocumentaryHumanitiesChannel.cn': '人文纪录频道', 'DongguanComprehensiveNewsChannel.cn': '东莞综合新闻频道', 'DragonTVInternational.cn': '东方卫视国际频道', 'DunhuangTV.cn': '敦煌电视台', 'FengshangShoppingChannel.cn': '风尚购物频道', 'FujianChildrensChannel.cn': '福建少儿频道', 'FujianComprehensiveChannel.cn': '福建综合频道', 'FujianStraitsTV.cn': '海峡卫视', 'GoldenEagleCartoon.cn': '金鹰卡通', 'GuangdongSatelliteTV.cn': '广东卫视', 'GuangxiVarietyTravelChannel.cn': '广西综艺旅游频道', 'GuangzhouTV.cn': '广州电视台', 'GuizhouTV.cn': '贵州卫视', 'HarbinComprehensiveNewsChannel.cn': '哈尔滨综合新闻频道', 'HarbinMovieChannel.cn': '哈尔滨影视频道', 'HebeiTV.cn': '河北卫视', 'HebiNewsChannel.cn': '鹤壁新闻频道', 'HeilongjiangTV.cn': '黑龙江卫视', 'HezhengTV.cn': '和政电视台', 'HighChannelTV.cn': 'High Channel TV', 'HunanEconomyChannel.cn': '湖南经视频道', 'HunanEntertainmentChannel.cn': '湖南娱乐频道', 'HunanNewsChannel.cn': '湖南新闻频道', 'HunanPoliticsLawChannel.cn': '湖南政法频道', 'HunanTV.cn': '湖南卫视', 'HunanWomensChannel.cn': '湖南女性频道', 'JiangsuCityChannel.cn': '江苏城市频道', 'JiangsuEducationalChannel.cn': '江苏教育频道', 'JiangsuMovieChannel.cn': '江苏影视频道', 'JiangsuPublicNewsChannel.cn': '江苏公共·新闻频道', 'JiangsuSatelliteTV.cn': '江苏卫视', 'JiangsuSportsLeisureChannel.cn': '江苏体育休闲频道', 'JiangsuVarietyChannel.cn': '江苏综艺频道', 'JiangxiChildrensChannel.cn': '江西少儿频道', 'JiangxiCityChannel.cn': '江西都市频道', 'JiangxiEconomyLifeChannel.cn': '江西经济生活频道', 'JiangxiMovieChannel.cn': '江西影视频道', 'JiangxiPublicAgricultureChannel.cn': '江西公共·农业频道', 'JiangxiTV.cn': '江西卫视', 'JilinCityChannel.cn': '吉林都市频道', 'JilinLifestyleChannel.cn': '吉林生活频道', 'JilinMovieChannel.cn': '吉林影视频道', 'JilinRuralChannel.cn': '吉林乡村频道', 'JingmenComprehensiveNewsChannel.cn': '荆门综合新闻频道', 'JiuquanTVNewsComprehensiveChannel.cn': '酒泉新闻综合频道', 'KangbaTV.cn': '康巴卫视', 'LanzhouComprehensiveNewsChannel.cn': '兰州综合新闻频道', 'LanzhouCultureTourismChannel.cn': '兰州文化旅游频道', 'LiangshanTV.cn': '凉山电视台', 'LiaoningTV.cn': '辽宁卫视', 'NanchangNewsGeneralistChannel.cn': '南昌新闻综合频道', 'NeiMonggolTV2MongolianCultureChannel.cn': '内蒙古蒙古语文化频道', 'NeiMonggolTV.cn': '内蒙古卫视', 'NingxiaSatelliteChannel.cn': '宁夏卫视', 'PingxiangTVNewsChannel.cn': '萍乡新闻频道', 'QianjiangChannel.cn': '潜江频道', 'QinghaiTV.cn': '青海卫视', 'QTV1.cn': '青岛电视台1', 'QTV2.cn': '青岛电视台2', 'QTV3.cn': '青岛电视台3', 'QTV4.cn': '青岛电视台4', 'QTV5.cn': '青岛电视台5', 'QTV6.cn': '青岛电视台6', 'ShandongSatelliteTV.cn': '山东卫视', 'ShandongTV.cn': '山东电视台', 'ShandongTVAgriculturalScienceChannel.cn': '山东农科频道', 'ShandongTVChildrensChannel.cn': '山东少儿频道', 'ShandongTVLifeChannel.cn': '山东生活频道', 'ShandongTVQiluChannel.cn': '山东齐鲁频道', 'ShandongTVSportsChannel.cn': '山东体育频道', 'ShandongTVVarietyChannel.cn': '山东综艺频道', 'ShenzhenSatelliteTV.cn': '深圳卫视', 'ShuozhouNewsComprehensiveChannel.cn': '朔州新闻综合频道', 'SichuanSatelliteTV.cn': '四川卫视', 'SichuanTVWomenandChildrenChannel.cn': '四川妇女儿童频道', 'SipingTV.cn': '四平电视台', 'TianjinTV.cn': '天津卫视', 'TonghuaTV.cn': '通化电视台', 'TVBRICSChinese.cn': 'TV BRICS中文', 'VoATVChina.cn': '美国之音中文电视', 'XianBusinessInformationChannel.cn': '西安商务资讯频道', 'XianSilkRoadChannel.cn': '西安丝路频道', 'XiamenStarTVChina.cn': '厦门卫视', 'XinjiangTV1.cn': '新疆电视台1', 'XinjiangTV2.cn': '新疆电视台2', 'XinjiangTV3.cn': '新疆电视台3', 'XinjiangTV5.cn': '新疆电视台5', 'XinjiangTV8.cn': '新疆电视台8', 'XizangTVChinese.cn': '西藏卫视汉语频道', 'XizangTVTibetan.cn': '西藏卫视藏语频道', 'XuzhouEconomicLifeChannel.cn': '徐州经济生活频道', 'YanbianCineseComprehensiveChannel.cn': '延边汉语综合频道', 'YanbianSatelliteTV.cn': '延边卫视', 'YichangSanxiaGeneralChannel.cn': '宜昌三峡综合频道', 'YichangSanxiaTravelLifeChannel.cn': '宜昌三峡旅游生活频道', 'YouManCartoonChannel.cn': '优漫卡通', 'YunnanSatelliteTV.cn': '云南卫视', 'ZhejiangChildrensChannel.cn': '浙江少儿频道', 'ZhejiangEconomicChannel.cn': '浙江经济生活频道', 'ZhejiangEducationTechnologyChannel.cn': '浙江教育科技频道', 'ZhejiangInternationalChannel.cn': '浙江国际频道', 'ZhejiangMinshengLeisure.cn': '浙江民生休闲频道', 'ZhejiangSatelliteTV.cn': '浙江卫视'}

NAME_MAP = {
    "Beijing Satellite TV": "北京衛視",
    "Anhui TV": "安徽衛視",
    "Hunan TV": "湖南衛視",
    "Jiangsu TV": "江蘇衛視",
    "Zhejiang TV": "浙江衛視",
    "Taiwan Television": "台視",
    "Formosa Television": "民視",
    "China Television": "中視",
    "Chinese Television System": "華視",
    "Public Television Service": "公視",
}


# 香港、台灣、澳門頻道中文名（按 tvg-id 對照，英文名改中文名）
HK_TW_MO_NAME_MAP = {
    # 香港
    "HongKongInternationalBusinessChannel.hk": "HOY國際財經台",
    "HOYInfotainment.hk": "HOY資訊台",
    "AsianDrama.hk": "亞洲劇台",
    "BSTV.hk": "BSTV香港財經台",
    "CelestialMovies.hk": "天映頻道",
    "MeiAhMovieChannel.hk": "美亞電影台",
    "PetClubTV.hk": "寵物俱樂部頻道",
    "PhoenixChineseChannel.hk": "鳳凰衛視中文台",
    "PhoenixInfoNewsChannel.hk": "鳳凰衛視資訊台",
    # 台灣
    "AXNAsia.sg": "AXN台灣",
    "BeautifulLifeTV.tw": "人生電視台",
    "CGNTVChinese.tw": "CGNTV中文台",
    "CinemaxAsia.sg": "Cinemax台灣",
    "CTiVariety.tw": "中天綜合台",
    "CTS.tw": "華視",
    "CTSNews.tw": "華視新聞資訊台",
    "DaAi1.tw": "大愛電視台",
    "DaAi2.tw": "大愛二台",
    "DaliTV.tw": "大立電視台",
    "DiscoveryAsiaTaiwan.tw": "Discovery探索頻道台灣",
    "EBCFinancialNews.tw": "東森財經新聞台",
    "EBCForeignMovie.tw": "東森洋片台",
    "EBCNews.tw": "東森新聞台",
    "FTV.tw": "民視",
    "FTVOne.tw": "民視第一台",
    "Good2.tw": "好消息2台",
    "GoodTV.tw": "好消息電視台",
    "HakkaTV.tw": "客家電視台",
    "HBOAsia.sg": "HBO台灣",
    "IndigenousTV.tw": "原住民族電視台",
    "NTDTVAsiaPacific.us": "新唐人亞太電視台",
    "PTS3.tw": "公視3台",
    "SETNews.tw": "三立新聞台",
    "SJTV.tw": "信吉衛視",
    "SupremeMasterTV.tw": "無上師電視台",
    "TaiwanIndigenousTV.tw": "台灣原住民族電視台",
    "TTV.tw": "台視",
    "TTVNews.tw": "台視新聞台",
    "TVBSNews.tw": "TVBS新聞台",
    "TVBSAsia.tw": "TVBS亞洲台",
    "WXTV.tw": "唯心電視台",
    # 澳門
    "CanalMacau.mo": "澳門葡文台",
    "LotusTV.mo": "澳門蓮花衛視",
    "TDMEntertainment.mo": "澳門綜藝頻道",
    "TDMInformation.mo": "澳門資訊頻道",
    "TDMOuMun.mo": "澳視澳門台",
    "TDMSports.mo": "澳門體育頻道",
    "TDMMacauSatellite.mo": "澳門衛星頻道",
}

# Carson 台灣頻道名單（繁體中文），台灣分組按此順序排列
TW_ORDER = ['民視', 'CNN新聞台', '台視', '人間衛視', '中視', '大愛電視台', '華視', '霹靂台灣台', '公共電視台', '公視台語台', '好消息衛星', '原住民頻道', '客家電視台', 'BBC Earth', 'Discovery', 'TLC旅遊生活頻道', '動物星球', 'NHK', 'Nick Jr. 頻道', 'CN 卡通頻道', '東森幼幼台', '緯來綜合台', '八大第 1 台', '八大綜合台', '三立台灣台', '三立都會台', '超視', '東森綜合台', '中天綜合台', '彰化資訊台', '東森購物 2 台', 'momo 2 台', '東風衛視', 'MUCH TV', '中天娛樂台', '三大一台', '八大戲劇台', 'TVBS 歡樂台', '緯來戲劇台', '高點綜合台', 'JET-TV', '東森購物 3 台', '東森購物 1 台', 'momo 1 台', '壹電視新聞台', '年代新聞台', '東森新聞台', '民視新聞台', '三立新聞台', 'TVBS新聞台', 'TVBS', '東森財經新聞台', '非凡新聞台', 'ViVa 1 台', '東森購物 5 台', 'Warner TV', '東森電影台', '緯來電影台', '冠軍電視台', 'HBO', '東森洋片台', 'LS TIME 電影台', '好萊塢電影台', 'AXN', '緯來育樂台', 'CINEMAX', '緯來體育台', '愛爾達體育1台', '愛爾達體育2台', '愛爾達體育3台', 'DAZN 1', 'DAZN 2', 'MOMO 綜合台', '緯來日本台', 'BBC Lifestyle Channel', '國興衛視', '八大娛樂台', '東森戲劇台', 'NHK新聞資訊台', '信吉電視台', '海豚綜合台', '台藝衛視', 'Z頻道', '天良綜合台', '世界衛視', '非凡商業台', '高點育樂台', '鏡電視新聞台', '運通財經台', 'SBN全球財經', '大愛二台', '誠心電視台', '彰化生活台', '台灣綜合台', '三立 iNEWS', 'MTV綜合電視台', '信大電視台', '好消息二台', '慈悲電視台', '寰宇新聞台', '十方法界', '華藏佛教頻道', 'Animax 卡通台', '冠軍夢想台', '全大電視台', '公視兒少台', '正德電視台', '華視教育體育文化台', '台灣番薯電視台', '富立電視台', '華藝台灣台', '紅豆電視台', '新天地民俗台', '三聖電視台', '威達超舜生活台', '天美麗電視台', '大立電視台', '双子衛視', '國會頻道 1', '國會頻道 2', '唯心電視台', '希望電視台', '寶島文化台', '生命電視台', '寰宇新聞台灣台', '華視新聞資訊台', '民視第一台', '民視台灣台', '中視菁采台', '中視新聞台', '台視新聞台', '台視財經台', '台視綜合台', 'Taiwan Plus', 'SMART知識頻道', 'BBC NEWS', '法國 TV-5', '德國之聲亞洲台', '阿里郎電視台', '新唐人亞太台', 'FRANCE 24', 'NiceTV靖天歡樂台', '靖天綜合台', '靖洋卡通台Nice Bingo', '靖天卡通台', '靖天資訊台', '靖天育樂台', '靖天映畫台', 'KLT 靖天國際台', '靖天日本台', '亞洲旅遊台', '博斯高球 一台', '博斯高球 二台', '博斯運動 一台', '博斯運動 二台', '博斯網球台', '博斯魅力台', '博斯無限台', '博斯無限2台', 'Love Nature', '樂活頻道', '潘朵啦粉紅台', '彩虹頻道', 'HAPPY', 'HI-PLAY', 'HOT', '松視 1 台', '松視 2 台']

# 台灣同品牌頻道相鄰排序用（如民視/民視第一台/民視台灣台）
TW_BRANDS = ["民視", "台視", "中視", "華視", "東森", "三立", "八大", "TVBS",
             "中天", "非凡", "公視", "公共電視", "大愛", "好消息", "寰宇",
             "年代", "鏡電視", "新唐人", "亞洲", "國會", "原住民", "客家",
             "信吉", "唯心", "大立", "台灣番薯", "人間衛視", "超視", "壹電視"]

US_ORDER = ["NBC", "CBS", "PBS", "ABC新聞", "Fox天氣", "WeatherNation天氣",
            "NBA TV", "ESPN", "ESPN2", "ESPNU", "Fox體育1", "NHL電視網",
            "Paramount電視網", "TBS"]
US_PINNED = [
    ("NBC", "https://amg01438-amg01438c8-vizio-us-10941.playouts.now.amagi.tv/playlist.m3u8"),
    ("NBC", "https://amg01438-amg01438c11-vizio-us-10928.playouts.now.amagi.tv/playlist.m3u8"),
    ("CBS", "https://amg01438-amg01438c32-vizio-us-10898.playouts.now.amagi.tv/playlist.m3u8"),
    ("CBS", "https://amg01438-amg01438c9-vizio-us-10858.playouts.now.amagi.tv/playlist.m3u8"),
    ("PBS", "https://pbs.lls.cdn.pbs.org/est/index.m3u8"),
    ("PBS", "https://hls-kmosdt.lls.cdn.pbs.org/hls/live/index.m3u8"),
    ("ABC新聞", "https://abcnews-livestreams.akamaized.net/out/v1/173a6e46d5c5423d9611bc7fb7899c73/abcn-live-05-cmaf-manifest/abcn-live-05-index.m3u8"),
    ("ABC新聞", "https://abcnews-livestreams.akamaized.net/out/v1/9a9ee355c85a41139f57059aa69e2dbb/abcn-live-06-cmaf-manifest/abcn-live-06-index.m3u8"),
    ("Fox天氣", "https://aka-live1050.delivery.roku.com/2ff50939-341e-4fa8-becf-718769322f14/t2-origin/out/v1/live.m3u8"),
    ("Fox天氣", "https://amg00488-foxdigital-amg00488c4-vizio-us-900.playouts.now.amagi.tv/playlist.m3u8"),
    ("WeatherNation天氣", "https://aka-live1050.delivery.roku.com/90ba101a-eef0-4c48-b464-b5ef935b5dcb/t2-origin/out/v1/live.m3u8"),
    ("NBA TV", "http://23.237.104.106:8080/USA_NBA/index.m3u8"),
    ("ESPN", "http://85.237.89.160:9590/usa-s/ESPN-HD/index.m3u8"),
    ("ESPN2", "http://85.237.89.160:9590/usa-s/ESPN-2-HD/index.m3u8"),
    ("ESPNU", "http://85.237.89.160:9590/usa-s/ESPN-U-HD/index.m3u8"),
    ("Fox體育1", "http://85.237.89.160:9590/usa-s/FOX-SPORTS-1/index.m3u8"),
    ("NHL電視網", "https://nhl-firetv.amagi.tv/playlist.m3u8"),
    ("Paramount電視網", "http://23.237.104.106:8080/USA_PARAMOUNT_NETWORK/index.m3u8"),
    ("TBS", "https://turnerlive.warnermediacdn.com/hls/live/2023172/tbseast/slate/VIDEO_0_3564000.m3u8"),
]

# 聚合來源/舊名稱 -> 統一頻道名；同台多條線路歸入同一組作備用
NAME_ALIASES = {'大愛電視': '大愛電視台', '好消息': '好消息衛星', '好消息電視台': '好消息衛星', '好消息2台': '好消息二台', 'TVBS新聞': 'TVBS新聞台', 'TVBS 歡樂台': 'TVBS 歡樂台', 'TVBS歡樂台': 'TVBS 歡樂台', '華視新聞': '華視新聞資訊台', '中視新聞': '中視新聞台', '台視新聞': '台視新聞台', '台視財經': '台視財經台', '三立新聞iNEWS': '三立 iNEWS', '國會頻道1': '國會頻道 1', '國會頻道2': '國會頻道 2', '國會頻道1台': '國會頻道 1', '國會頻道2台': '國會頻道 2', 'SMART知識台': 'SMART知識頻道', 'Nice TV 靖天歡樂台': 'NiceTV靖天歡樂台', 'Nice TV靖天歡樂台': 'NiceTV靖天歡樂台', '靖洋卡通Nice Bingo': '靖洋卡通台Nice Bingo', 'KLT-靖天國際台': 'KLT 靖天國際台', '靖天映畫': '靖天映畫台', '博斯高球台': '博斯高球 一台', 'TVBS新闻': 'TVBS新聞台', '东森新闻': '東森新聞台', '东森财经新闻': '東森財經新聞台', '东森戏剧': '東森戲劇台', '东森洋片': '東森洋片台', '东森综合': '東森綜合台', '东森电影': '東森電影台', '三立新闻台': '三立新聞台', '台视新闻台': '台視新聞台', '公视台语台': '公視台語台', '民视第一台': '民視第一台', '民视新闻台': '民視新聞台', '民视台湾台': '民視台灣台', '中视新闻台': '中視新聞台', '八大戏剧': '八大戲劇台', '八大第一': '八大第 1 台', '八大综合': '八大綜合台', '寰宇新闻': '寰宇新聞台', '华视新闻': '華視新聞資訊台', '年代新闻': '年代新聞台', '非凡新闻': '非凡新聞台', '大爱电视': '大愛電視台', '人间卫视': '人間衛視', '纬来综合': '緯來綜合台', '纬来电影': '緯來電影台', '纬来日本': '緯來日本台', '纬来体育': '緯來體育台', '東森新聞': '東森新聞台', '東森財經新聞': '東森財經新聞台', 'Smart知識台': 'SMART知識頻道', '三立台湾台': '三立台灣台', '东森幼幼台': '東森幼幼台', '纬来体育台': '緯來體育台', '纬来戏剧台': '緯來戲劇台', '纬来日本台': '緯來日本台', '纬来综合台': '緯來綜合台', '纬来育乐台': '緯來育樂台', '八大娱乐台': '八大娛樂台', '八大第一台': '八大第 1 台', '八大综合台': '八大綜合台', '公视': '公共電視台', '东森超视': '超視', 'TVBS亚洲': 'TVBS亞洲台', '博斯高球二台': '博斯高球 二台', '博斯運動一台': '博斯運動 一台', '博斯運動二台': '博斯運動 二台', '博斯無限二台': '博斯無限2台', '東森購物一台': '東森購物 1 台', '東森購物二台': '東森購物 2 台', '東森購物三台': '東森購物 3 台', '東森購物1台': '東森購物 1 台', '東森購物2台': '東森購物 2 台', '東森購物3台': '東森購物 3 台', 'Nick Jr. 兒童頻道': 'Nick Jr. 頻道', 'ARIRANG阿里郎頻道': '阿里郎電視台', 'DW德國之聲': '德國之聲亞洲台', 'FRANCE24 英文台': 'FRANCE 24', 'NHK WORLD-JAPAN': 'NHK新聞資訊台', 'SBN全球財經台': 'SBN全球財經', 'AXN台灣': 'AXN', 'Cinemax台灣': 'CINEMAX', 'HBO台灣': 'HBO', 'Discovery探索頻道台灣': 'Discovery', '原住民族電視台': '原住民頻道', '台灣原住民族電視台': '原住民頻道', '信吉衛視': '信吉電視台', '新唐人亞太電視台': '新唐人亞太台', '公視': '公共電視台', '民视': '民視', '台视': '台視', '中视': '中視', '华视': '華視', '中天娱乐': '中天娛樂台', '三立都会': '三立都會台', '三立新闻': '三立新聞台', '非凡新闻': '非凡新聞台', '非凡商业台': '非凡商業台', '寰宇新闻': '寰宇新聞台', '年代新闻': '年代新聞台', '东森新闻': '東森新聞台', '东森超视': '超視', '东森财经': '東森財經新聞台', '东森电影': '東森電影台', '东森综合': '東森綜合台', '东森洋片': '東森洋片台', '东森戏剧': '東森戲劇台', '民视新闻台': '民視新聞台', '民视台湾台': '民視台灣台', '民视第一台': '民視第一台', '中视菁采': '中視菁采台', '中视新闻': '中視新聞台', '华视新闻': '華視新聞資訊台', '台视新闻': '台視新聞台', '纬来日本': '緯來日本台', '纬来电影': '緯來電影台', '纬来体育': '緯來體育台', '纬来育乐': '緯來育樂台', '大爱1台': '大愛電視台', '大爱2台': '大愛二台', '大立电视台': '大立電視台', '番薯台': '台灣番薯電視台', '人间卫视': '人間衛視', '八大戏剧台': '八大戲劇台', 'DAZN体育1': 'DAZN 1', 'DAZN体育2': 'DAZN 2', 'Pet Club TV': '寵物俱樂部頻道', '凤凰中文': '鳳凰衛視中文台', '凤凰资讯': '鳳凰衛視資訊台', '美亚电影': '美亞電影台', '美亚电影台': '美亞電影台', '天映频道': '天映頻道', '澳视澳门': '澳視澳門台', '澳视卫星': '澳門衛星頻道', '澳门体育': '澳門體育頻道', '澳门综艺': '澳門綜藝頻道', '莲花卫视': '澳門蓮花衛視', 'RTHK TV 31': 'RTHK電視31', 'RTHK TV 32': 'RTHK電視32', 'RTHK TV 33': 'RTHK電視33', 'RTHK TV 34': 'RTHK電視34', 'RTHK TV 35': 'RTHK電視35', 'RTHK31': 'RTHK電視31', 'RTHK32': 'RTHK電視32', '港台電視31 (官方)': 'RTHK電視31', '港台電視32 (官方)': 'RTHK電視32', '港台电视31': 'RTHK電視31', '港台电视32': 'RTHK電視32'}
ALIAS_REGION = {"TVBS新闻": "台灣", "东森新闻": "台灣", "东森财经新闻": "台灣", "东森戏剧": "台灣", "东森洋片": "台灣", "东森综合": "台灣", "东森电影": "台灣", "三立新闻台": "台灣", "台视新闻台": "台灣", "公视台语台": "台灣", "民视第一台": "台灣", "民视新闻台": "台灣", "民视台湾台": "台灣", "中视新闻台": "台灣", "八大戏剧": "台灣", "八大第一": "台灣", "八大综合": "台灣", "寰宇新闻": "台灣", "华视新闻": "台灣", "年代新闻": "台灣", "非凡新闻": "台灣", "大爱电视": "台灣", "人间卫视": "台灣", "纬来综合": "台灣", "纬来电影": "台灣", "纬来日本": "台灣", "纬来体育": "台灣", "東森新聞": "台灣", "東森財經新聞": "台灣", "Smart知識台": "台灣", "三立台湾台": "台灣", "东森幼幼台": "台灣", "纬来体育台": "台灣", "纬来戏剧台": "台灣", "纬来日本台": "台灣", "纬来综合台": "台灣", "纬来育乐台": "台灣", "八大娱乐台": "台灣", "八大第一台": "台灣", "八大综合台": "台灣", "公视": "台灣", "东森超视": "台灣", "TVBS亚洲": "台灣", "博斯運動一台": "台灣", "博斯運動二台": "台灣", "博斯無限二台": "台灣", '大愛電視': '台灣', '好消息': '台灣', '好消息電視台': '台灣', '好消息2台': '台灣', 'TVBS新聞': '台灣', 'TVBS 歡樂台': '台灣', 'TVBS歡樂台': '台灣', '華視新聞': '台灣', '中視新聞': '台灣', '台視新聞': '台灣', '台視財經': '台灣', '三立新聞iNEWS': '台灣', '國會頻道1': '台灣', '國會頻道2': '台灣', '國會頻道1台': '台灣', '國會頻道2台': '台灣', 'SMART知識台': '台灣', 'Nice TV 靖天歡樂台': '台灣', 'Nice TV靖天歡樂台': '台灣', '靖洋卡通Nice Bingo': '台灣', 'KLT-靖天國際台': '台灣', '靖天映畫': '台灣', '博斯高球台': '台灣', '博斯高球二台': '台灣', '東森購物一台': '台灣', '東森購物二台': '台灣', '東森購物三台': '台灣', '東森購物1台': '台灣', '東森購物2台': '台灣', '東森購物3台': '台灣', 'Nick Jr. 兒童頻道': '台灣', 'ARIRANG阿里郎頻道': '台灣', 'DW德國之聲': '台灣', 'FRANCE24 英文台': '台灣', 'NHK WORLD-JAPAN': '台灣', 'SBN全球財經台': '台灣', 'AXN台灣': '台灣', 'Cinemax台灣': '台灣', 'HBO台灣': '台灣', 'Discovery探索頻道台灣': '台灣', '原住民族電視台': '台灣', '台灣原住民族電視台': '台灣', '信吉衛視': '台灣', '新唐人亞太電視台': '台灣', '公視': '台灣', '民视': '台灣', '台视': '台灣', '中视': '台灣', '华视': '台灣', '中天娱乐': '台灣', '三立都会': '台灣', '三立新闻': '台灣', '非凡新闻': '台灣', '非凡商业台': '台灣', '寰宇新闻': '台灣', '年代新闻': '台灣', '东森新闻': '台灣', '东森超视': '台灣', '东森财经': '台灣', '东森电影': '台灣', '东森综合': '台灣', '东森洋片': '台灣', '东森戏剧': '台灣', '民视新闻台': '台灣', '民视台湾台': '台灣', '民视第一台': '台灣', '中视菁采': '台灣', '中视新闻': '台灣', '华视新闻': '台灣', '台视新闻': '台灣', '纬来日本': '台灣', '纬来电影': '台灣', '纬来体育': '台灣', '纬来育乐': '台灣', '大爱1台': '台灣', '大爱2台': '台灣', '大立电视台': '台灣', '番薯台': '台灣', '人间卫视': '台灣', '八大戏剧台': '台灣', 'DAZN体育1': '台灣', 'DAZN体育2': '台灣', 'Pet Club TV': '香港', '凤凰中文': '香港', '凤凰资讯': '香港', '美亚电影': '香港', '美亚电影台': '香港', '天映频道': '香港', '澳视澳门': '澳門', '澳视卫星': '澳門', '澳门体育': '澳門', '澳门综艺': '澳門', '莲花卫视': '澳門', 'RTHK TV 31': '香港', 'RTHK TV 32': '香港', 'RTHK TV 33': '香港', 'RTHK TV 34': '香港', 'RTHK TV 35': '香港', 'RTHK31': '香港', 'RTHK32': '香港', '港台電視31 (官方)': '香港', '港台電視32 (官方)': '香港', '港台电视31': '香港', '港台电视32': '香港'}


def strip_backup_suffix(name):
    name = name.strip()
    name = re.sub(r"\s*「備用\d*」$", "", name)
    name = re.sub(r"\s*[（(](?:備用|备用)\d*[）)]$", "", name)
    return name.strip()


def canonical_name(region, name):
    """Return the unified channel name for HK/TW/MO, or None."""
    if region not in ("香港", "台灣", "澳門"):
        return None
    base = strip_backup_suffix(name)
    base = base.replace(" [Geo-blocked]", "").replace(" [地區限制]", "")
    base = re.sub(r"\s*\(\d+[pi]\)$", "", base)
    base = base.replace(" [非24小時]", "").strip()
    if base in NAME_ALIASES:
        return NAME_ALIASES[base]
    if base in TW_ORDER:
        return base
    if base in HK_TW_MO_NAME_MAP.values():
        return base
    if re.match(r"^RTHK電視3[1-5]$", base):
        return base
    return None


# 中國大陸城市台隸屬省（名稱前加省名，如廣東東莞綜合新聞頻道）
CN_CITY_PROVINCE = {
    "安顺": "贵州", "白城": "吉林", "潮州": "广东", "赤峰": "内蒙古",
    "楚雄": "云南", "滁州": "安徽", "东莞": "广东", "敦煌": "甘肃",
    "广州": "广东", "哈尔滨": "黑龙江", "鹤壁": "河南", "和政": "甘肃",
    "荆门": "湖北", "酒泉": "甘肃", "兰州": "甘肃", "凉山": "四川",
    "南昌": "江西", "萍乡": "江西", "潜江": "湖北", "青岛": "山东",
    "四平": "吉林", "通化": "吉林", "西安": "陕西", "徐州": "江苏",
    "延边": "吉林", "宜昌": "湖北",
}

# 美國頻道名常見後綴/詞彙中文化（ABC/CBS 等台名保留，如 CBS新聞、ABC體育）
US_NAME_RULES = [
    (r"\bNews Live\b", "新聞直播"), (r"\bNews\b", "新聞"),
    (r"\bSports\b", "體育"), (r"\bSport\b", "體育"),
    (r"\bMovies\b", "電影"), (r"\bMovie\b", "電影"), (r"\bCinema\b", "電影"),
    (r"\bMusic\b", "音樂"), (r"\bKids\b", "兒童"), (r"\bFamily\b", "家庭"),
    (r"\bWeather\b", "天氣"), (r"\bBusiness\b", "財經"), (r"\bHistory\b", "歷史"),
    (r"\bComedy\b", "喜劇"), (r"\bDrama\b", "劇集"), (r"\bCrime\b", "犯罪"),
    (r"\bClassic\b", "經典"), (r"\bChannel\b", "頻道"), (r"\bNetwork\b", "電視網"),
    (r"\bTelevision\b", "電視"), (r"\bLive\b", "直播"), (r"\bRadio\b", "電台"),
    (r"\bTravel\b", "旅遊"), (r"\bFood\b", "美食"), (r"\bHealth\b", "健康"),
    (r"\bScience\b", "科學"), (r"\bNature\b", "自然"), (r"\bAnimal Planet\b", "動物星球"),
    (r"\bNational Geographic\b", "國家地理"), (r"\bDiscovery\b", "探索頻道"),
    (r"\bUnited States\b", "美國"), (r"\bAmerica\b", "美國"), (r"\bWest\b", "西部"),
    (r"\bEast\b", "東部"), (r"\bCity\b", "城市"), (r"\bGovernment\b", "政府"),
    (r"\bPublic\b", "公共"), (r"\bLife\b", "生活"), (r"\bLove\b", "愛情"),
    (r"\bAction\b", "動作"), (r"\bReality\b", "真人秀"), (r"\bShow\b", "節目"),
]

# 中國大陸聚合源名稱統一（CCTV/衛視）
CN_ALIASES = {
    "CCTV1": "CCTV1综合", "CCTV-1": "CCTV1综合", "CCTV2": "CCTV2财经", "CCTV-2": "CCTV2财经",
    "CCTV3": "CCTV3综艺", "CCTV-3": "CCTV3综艺", "CCTV4": "CCTV4中文国际", "CCTV-4": "CCTV4中文国际",
    "CCTV5": "CCTV5体育", "CCTV-5": "CCTV5体育", "CCTV5+": "CCTV5+体育赛事", "CCTV-5+": "CCTV5+体育赛事",
    "CCTV6": "CCTV6电影", "CCTV-6": "CCTV6电影", "CCTV7": "CCTV7国防军事", "CCTV-7": "CCTV7国防军事",
    "CCTV8": "CCTV8电视剧", "CCTV-8": "CCTV8电视剧", "CCTV9": "CCTV9纪录", "CCTV-9": "CCTV9纪录",
    "CCTV10": "CCTV10科教", "CCTV-10": "CCTV10科教", "CCTV11": "CCTV11戏曲", "CCTV-11": "CCTV11戏曲",
    "CCTV12": "CCTV12社会与法", "CCTV-12": "CCTV12社会与法", "CCTV13": "CCTV13新闻", "CCTV-13": "CCTV13新闻",
    "CCTV14": "CCTV14少儿", "CCTV-14": "CCTV14少儿", "CCTV15": "CCTV15音乐", "CCTV-15": "CCTV15音乐",
    "CCTV-15 音乐": "CCTV15音乐", "CCTV16": "CCTV16奥林匹克", "CCTV-16": "CCTV16奥林匹克",
    "CCTV17": "CCTV17农业农村", "CCTV-17": "CCTV17农业农村",
    "CCTV4K": "CCTV4K超高清", "CCTV8K": "CCTV8K超高清",
    "CETV1": "中国教育电视台1", "CETV2": "中国教育电视台2", "CETV3": "中国教育电视台3", "CETV4": "中国教育电视台4",
    "风云剧场": "CCTV风云剧场", "兵器科技": "CCTV兵器科技", "第一剧场": "CCTV第一剧场",
    "央视台球": "CCTV台球", "风云足球": "CCTV风云足球", "高尔夫网球": "CCTV高尔夫·网球",
    "世界地理": "CCTV世界地理", "风云音乐": "CCTV风云音乐", "女性时尚": "CCTV女性时尚",
    "怀旧剧场": "CCTV怀旧剧场", "央视文化精品": "CCTV文化精品", "卫生健康": "CCTV卫生健康",
}

def cn_canonical(name):
    base = re.sub(r"\s*\(\d+[pi]\)$", "", strip_backup_suffix(name)).strip()
    if base in CN_ALIASES:
        return CN_ALIASES[base]
    # CCTV 名稱統一為 CCTV5体育 這種格式（無連字號、簡體中文後綴）
    normalized = re.sub(r"^CCTV-(\d)", r"CCTV\1", base)
    if normalized in CN_NAME_MAP.values():
        return normalized
    if base.endswith("卫视") or base in CN_NAME_MAP.values():
        return base
    return None

def localize_name(info, region):
    head, sep, name = split_extinf(info)
    if not sep:
        return info
    match = re.search(r'tvg-id="([^"@]+)', info, re.IGNORECASE)
    tvg_id = match.group(1) if match else None
    if region == "中国大陆":
        chinese = CN_NAME_MAP.get(tvg_id) if tvg_id else None
    elif region in ("香港", "台灣", "澳門"):
        chinese = HK_TW_MO_NAME_MAP.get(tvg_id) if tvg_id else None
    else:
        chinese = None
    if chinese:
        if region == "中国大陆":
            for city, province in CN_CITY_PROVINCE.items():
                if chinese.startswith(city) and not chinese.startswith(province):
                    chinese = province + chinese
                    break
        canonical = canonical_name(region, chinese)
        if canonical:
            return head + sep + canonical
        quality = re.search(r"\((?:\d+[pi]|4K|8K)\)", name)
        suffix = f" {quality.group(0)}" if quality else ""
        if "[Not 24/7]" in name:
            suffix += " [非24小时]" if region == "中国大陆" else " [非24小時]"
        return head + sep + chinese + suffix
    canonical = canonical_name(region, name)
    if canonical:
        return head + sep + canonical
    if region == "中国大陆":
        cn_name = cn_canonical(name)
        if cn_name:
            quality = re.search(r"\((\d+[pi])\)", name)
            suffix = f" ({quality.group(1)})" if quality else ""
            return head + sep + cn_name + suffix
    if region in ("香港", "台灣", "澳門"):
        name = name.replace(" [Geo-blocked]", "").replace(
            "[Not 24/7]", "[非24小時]"
        )
        info = head + sep + name
    if region == "美國":
        name = name.replace(" [Geo-blocked]", "").replace("[Not 24/7;Geo-blocked]", "[非24小時]").replace("[Not 24/7]", "[非24小時]")
        for pattern, replacement in US_NAME_RULES:
            name = re.sub(pattern, replacement, name)
        name = re.sub(r"\s+", " ", name).strip()
        return head + sep + name
    if region != "台灣":
        return info
    for english, chinese in NAME_MAP.items():
        if name == english or name.startswith(english + " ("):
            return head + sep + chinese + name[len(english):]
    return info



def channel_rank(item):
    (region, _key), entries = item
    name = split_extinf(entries[0][0])[2] if entries else ""
    if region == "香港":
        order = [
            (r"^ViuTV", 0),
            (r"Now|NOW", 1),
            (r"翡翠台|Jade", 2),
            (r"明珠台|Pearl|Golden Jade", 3),
            (r"TVB Plus|TVBPlus", 3),
            (r"無線新聞|无线新闻|TVB.*[Nn]ews", 4),
            (r"^HOY TV", 5),
            (r"HOY International|Hong Kong International Business|HOY國際", 6),
            (r"HOY Infotainment|HOY資訊|HOY资讯|HOY78|有線新聞|有线新闻", 7),
            (r"RTHK|港台", 8),
        ]
        for pattern, rank in order:
            if re.search(pattern, name):
                number = re.search(r"RTHK電視(\d+)", name)
                return (0, rank, int(number.group(1)) if number else 0)
        return (0, 9, 0)
    if region == "中国大陆":
        # CCTV1–17 在大陸分組最前，CCTV4K/8K 緊隨其後
        base = strip_backup_suffix(name)
        if base.startswith("CCTV4K"):
            return (3, 100, 0)
        if base.startswith("CCTV8K"):
            return (3, 101, 0)
        match = re.match(r"^CCTV(\d+)(\+)?", base)
        if match:
            return (3, int(match.group(1)) * 2 + (1 if match.group(2) else 0), 0)
        return (3, 500, 0)
    if region == "美國":
        base = strip_backup_suffix(name)
        return (4, US_ORDER.index(base) if base in US_ORDER else 500, 0)
    if region == "台灣":
        base = strip_backup_suffix(name)
        # 台灣新聞台 YouTube 線排在台灣分組最前面，名稱與原頻道相同
        if str(_key).startswith("__yt__"):
            return (1, -1, TW_ORDER.index(base) if base in TW_ORDER else 500)
        if base == "中天新聞台":
            return (1, 900, 0)
        idx = TW_ORDER.index(base) if base in TW_ORDER else 500
        # 台灣新聞台排在一起、綜合台排在一起；同分類內同品牌相鄰
        # （如民視、民視第一台、民視台灣台），品牌位置取其在原清單的最前成員
        brand = next((b for b in TW_BRANDS if base.startswith(b)), None)
        if brand:
            brand_idx = min(
                (i for i, n in enumerate(TW_ORDER) if n.startswith(brand)),
                default=idx,
            )
        else:
            brand_idx = idx
        # 品牌優先：同品牌所有頻道（含新聞台、綜合台）排在一起，
        # 品牌內主頻道先、新聞台後
        is_news = 1 if ("新聞" in base or "iNEWS" in base) else 0
        return (1, brand_idx, is_news * 1000 + idx)
    return ({"澳門": 2, "中国大陆": 3, "美國": 4}.get(region, 5), 0, 0)

def main():
    previous = parse_playlist(OUTPUT.read_text(encoding="utf-8-sig")) if OUTPUT.exists() else []
    groups = {}
    seen_urls = set()
    successful = 0
    failed_regions = set()
    max_sources = 4

    def add_entry(region, info, options, stream_url, front=False, key_override=None):
        if region not in SOURCES or stream_url in seen_urls or stream_url in BLOCKED_URLS:
            return
        if any(host in stream_url for host in BLOCKED_HOSTS):
            return
        if re.search(r'tvg-country="(?:JP|KR)"', info, re.IGNORECASE):
            return
        # Carson 2026-12-15 指定刪除所有緯來頻道及愛爾達體育
        if re.search(r"緯來|纬来|Videoland|愛爾達體育|爱尔达体育|ELTA.*Sport", split_extinf(info)[2], re.IGNORECASE):
            return
        # Carson 2026-12-31：湖南卫视只留實測替換線，其餘全刪
        if re.search(r"湖南[卫衛]视|HunanTV\.cn", info) and stream_url not in {
            "http://hlsal-ldvt.qing.mgtv.com/nn_live/nn_x64/dWlwPTEyNy4wLjAuMSZ1aWQ9cWluZy1jbXMmbm5fdGltZXpvbmU9OCZjZG5leF9pZD1hbF9obHNfbGR2dCZ1dWlkPTliODY4NmU5ZTM2YzYwMmMmZT02OTE0NjA0JnY9MSZpZD1ITldTWkdTVCZzPTcwN2RiYTc2YzJjNmJmMTQ4MmUyZGYzOWU2NWM3YWFi/HNWSZGST.m3u8",
            "http://192.151.150.154/live/hnws4k.m3u8",
            "http://107.150.60.122/live/hnwshd.m3u8",
        }:
            return
        # Carson 2026-12-31：五衛視只留實測替換線，其餘全刪
        if re.search(r"(江苏|江蘇|东方|東方|浙江|北京|四川)[卫衛]视|JiangsuSatelliteTV|ZhejiangSatelliteTV|BeijingSatelliteTV|SichuanSatelliteTV|DragonTV\.cn", info) and "国际" not in info and "國際" not in info and stream_url not in {
            "http://74.91.26.218:82/live/jswshd.m3u8",
            "http://63.141.230.178:82/gslb/zbdq5.m3u8?id=jswshd",
            "http://218.104.239.114:9901/tsfile/live/0127_1.m3u8?key=txiptv&playlive=1&authid=0",
            "http://74.91.26.218:82/live/dfwshd.m3u8",
            "http://63.141.230.178:82/gslb/zbdq5.m3u8?id=dfwshd",
            "http://204.12.221.218:8181/3m1080p/dfwshd.m3u8",
            "http://74.91.26.218:82/live/zjwshd.m3u8",
            "http://63.141.230.178:82/gslb/zbdq5.m3u8?id=zjwshd",
            "http://ali-xwl.cztv.com/live/channel011080Plxw.m3u8",
            "http://63.141.230.178:82/gslb/zbdq5.m3u8?id=bjwshd",
            "http://204.12.221.218:8181/3m1080p/bjwshd.m3u8",
            "http://107.150.60.122/live/bjwshd.m3u8",
            "http://60.187.244.18:9901/tsfile/live/0123_1.m3u8?key=txiptv&playlive=1&authid=0",
            "http://192.151.150.154/live/scwshd.m3u8",
            "http://107.150.60.122/live/scws4k.m3u8",
        }:
            return
        # Carson 2026-12-16：澳門頻道全部刪除；香港不動
        if region == "澳門":
            return
        # Carson 2026-12-16：美國頻道全部刪除，只留嚴格實測通過的主流台白名單
        if region == "美國" and not (key_override and str(key_override[1]).startswith("__us__")):
            return
        key = key_override or channel_key(info, region)
        group = groups.setdefault(key, [])
        limit = 3 if region in ("香港", "台灣", "澳門") else max_sources
        if key[1] == "viutv.hk":
            limit = 4
        if len(group) >= limit:
            return
        seen_urls.add(stream_url)
        # Some players split EXTINF on the first comma, so a user-agent
        # attribute (which contains commas) corrupts the channel name.
        # The #EXTVLCOPT option line still carries the user-agent.
        info = re.sub(r'\s+http-user-agent="[^"]*"', "", info)
        info = localize_name(set_region(info, region), region)
        if region in ("中国大陆", "香港", "台灣", "澳門"):
            # 部分播放器顯示 tvg-name 而非頻道名，同步為顯示名（大陸簡體、港澳台繁體）
            display = split_extinf(info)[2].replace('"', "")
            if re.search(r'tvg-name="[^"]*"', info):
                info = re.sub(r'tvg-name="[^"]*"', f'tvg-name="{display}"', info, count=1)
            else:
                info = re.sub(r"(#EXTINF:-1)", rf'\1 tvg-name="{display}"', info, count=1)
        entry = (info, options, stream_url)
        if front:
            group.insert(0, entry)
        else:
            group.append(entry)

    # Prioritize previously working Jade URL, without restoring removed regions.
    for info, options, stream_url in previous:
        region_match = re.search(r'group-title="([^"]+)"', info)
        region = region_match.group(1) if region_match else None
        if region == "香港" and re.search(r'tvg-id="Jade\.hk(?:@[^"]*)?"', info, re.IGNORECASE):
            add_entry(region, info, options, stream_url)


    # 固定線路優先寫入，確保 ViuTV 四條線路每次更新都保留。
    for region, name, tvg_id, urls in PINNED_CHANNELS:
        for stream_url in urls:
            add_entry(region, f'#EXTINF:-1 tvg-id="{tvg_id}" group-title="{region}",{name}', [], stream_url)

    for yt_name, yt_url in [
        ("東森新聞台", "https://www.youtube.com/watch?v=V1p33hqPrUk"),
        ("三立新聞台", "https://www.youtube.com/live/yeYC0mbSIOo"),
        ("TVBS新聞台", "https://www.youtube.com/watch?v=m_dhMSvUCIc"),
        ("非凡新聞台", "https://www.youtube.com/watch?v=wAUx3pywTt8"),
        ("寰宇新聞台", "https://www.youtube.com/watch?v=6IquAgfvYmc"),
        ("鏡電視新聞台", "https://www.youtube.com/@mnews-tw/live"),
        ("民視新聞台", "https://www.youtube.com/watch?v=ylYJSBUgaMA"),
        ("中視新聞台", "https://www.youtube.com/watch?v=TCnaIE_SAtM"),
        ("台視新聞台", "https://www.youtube.com/watch?v=9iRAqBMakXY"),
    ]:
        add_entry("台灣", f'#EXTINF:-1 group-title="台灣",{yt_name}', [], yt_url,
                  key_override=("台灣", f"__yt__{yt_name}"))

    # 美國主流台白名單（2026-12-16 嚴格審批：89 條候選雲端 ffprobe 實測，
    # 只留解碼有畫面有聲音者；CNN/Fox News/HBO/FX/HGTV 等雲端 404/403 不加）
    for us_name, us_url in US_PINNED:
        add_entry("美國", f'#EXTINF:-1 group-title="美國",{us_name}', [], us_url,
                  key_override=("美國", f"__us__{us_name}"))

    for cn_url in CN_EXTRA_SOURCES:
        try:
            print(f"正在同步大陸聚合來源：{cn_url}")
            cn_entries = parse_playlist(download(cn_url))
            def cn_tag(entry):
                match = re.search(r"\[(1080|720|576)\]", entry[0])
                return int(match.group(1)) if match else 0
            added = 0
            for info, options, stream_url in sorted(cn_entries, key=cn_tag, reverse=True):
                if stream_url.startswith("rtmp://") or ".flv" in stream_url:
                    continue
                raw_name = strip_backup_suffix(split_extinf(info)[2])
                if raw_name in NAME_ALIASES and ALIAS_REGION.get(raw_name) == "台灣":
                    before = len(seen_urls)
                    add_entry("台灣", info, options, stream_url)
                    added += len(seen_urls) - before
                    continue
                if cn_canonical(raw_name) is None:
                    continue
                tag = cn_tag((info, options, stream_url))
                if tag and not re.search(r"\(\d+p\)$", raw_name):
                    head, sep, _name = split_extinf(info)
                    info = head + sep + raw_name + f" ({tag}p)"
                before = len(seen_urls)
                add_entry("中国大陆", info, options, stream_url)
                added += len(seen_urls) - before
            print(f"大陸聚合來源新增 {added} 條線路")
        except Exception as error:
            print(f"大陸聚合來源更新失敗，原有頻道不受影響：{error}")

    for region, url in SOURCES.items():
        print(f"正在更新：{region}")
        try:
            content = download(url)
            entries = parse_playlist(content)
            if not content.lstrip("\ufeff").startswith("#EXTM3U") or not entries:
                raise ValueError("來源不是有效或非空的 M3U")
            successful += 1
            for info, options, stream_url in entries:
                add_entry(region, info, options, stream_url)
            print(f"完成：{region}")
        except Exception as error:
            failed_regions.add(region)
            print(f"更新失敗：{region}，原因：{error}")

    # Merge the additional Hong Kong playlist into the same IPTV.m3u output.
    try:
        print("正在同步香港補充播放列表")
        extra_content = download(HK_EXTRA_SOURCE)
        extra_entries = parse_playlist(extra_content)
        if not extra_content.lstrip("\ufeff").startswith("#EXTM3U") or not extra_entries:
            raise ValueError("香港補充來源無有效頻道")
        for info, options, stream_url in extra_entries:
            add_entry("香港", info, options, stream_url)
        print(f"香港補充來源收到 {len(extra_entries)} 條線路")
    except Exception as error:
        print(f"香港補充來源更新失敗，原有頻道不受影響：{error}")

    for extra_url in EXTRA_SOURCES:
        try:
            print(f"正在同步聚合來源：{extra_url}")
            extra_entries = parse_playlist(download(extra_url))
            added = 0
            for info, options, stream_url in extra_entries:
                if stream_url.startswith("rtmp://") or ".flv" in stream_url:
                    continue
                raw_name = strip_backup_suffix(split_extinf(info)[2])
                region = ALIAS_REGION.get(raw_name)
                canonical = NAME_ALIASES.get(raw_name)
                if canonical is None and raw_name in TW_ORDER:
                    region, canonical = "台灣", raw_name
                if region is None or canonical in ("翡翠台", "明珠台", "HOY TV"):
                    continue
                if canonical and ("靖天" in canonical or "博斯" in canonical):
                    continue
                before = len(seen_urls)
                add_entry(region, info, options, stream_url)
                added += len(seen_urls) - before
            print(f"聚合來源新增 {added} 條線路")
        except Exception as error:
            print(f"聚合來源更新失敗，原有頻道不受影響：{error}")

    if successful == 0:
        raise RuntimeError("所有直播源下載失敗，保留舊播放列表")

    # Keep old channels from a region only when that region fails to update.
    for info, options, stream_url in previous:
        region_match = re.search(r'group-title="([^"]+)"', info)
        region = region_match.group(1) if region_match else None
        if region in failed_regions:
            add_entry(region, info, options, stream_url)

    def quality_rank(entry):
        name = split_extinf(entry[0])[2]
        if "4K" in name or "2160p" in name:
            return 2160
        match = re.search(r"\((\d+)p\)", name)
        return int(match.group(1)) if match else 0

    playlist = ["#EXTM3U"]
    for (region, _key), entries in sorted(groups.items(), key=channel_rank):
        if region == "中国大陆":
            entries = sorted(entries, key=quality_rank, reverse=True)
        for index, (info, options, stream_url) in enumerate(entries):
            if index:
                info = backup_info(info, index)
                if region == "中国大陆":
                    info = info.replace("備用", "备用")
            playlist.extend([info, *options, stream_url])

    if len(playlist) == 1:
        raise RuntimeError("沒有取得任何頻道，保留舊播放列表")

    temporary = OUTPUT.with_suffix(".m3u.tmp")
    temporary.write_text("\n".join(playlist) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    print(f"更新完成！共 {sum(len(v) for v in groups.values())} 條線路")

if __name__ == "__main__":
    main()
