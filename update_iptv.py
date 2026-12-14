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

OUTPUT = Path("IPTV.m3u")

# 固定保留的頻道線路：即使上游來源日後移除，自動更新時仍會寫入播放列表。
PINNED_CHANNELS = [
    ("香港", "ViuTV", "ViuTV.hk", [
        "http://php.jdshipin.com/TVOD/iptv.php?id=viutv2",
        "http://php.jdshipin.com/TVOD/iptv.php?id=viutv",
        "http://r.jdshipin.com/vSJvl",
        "http://r.jdshipin.com/TcKr2",
    ]),
    ("香港", "Now新聞台", "NowNews.hk", [
        "http://cdn5.163189.xyz/163189/now",
    ]),
    ("香港", "翡翠台", "Jade.hk", [
        "http://php.jdshipin.com:8880/TVOD/iptv.php?id=fct3",
    ]),
    ("香港", "翡翠台北美版", "JadeNA.hk", [
        "http://php.jdshipin.com:8880/TVOD/iptv.php?id=j1",
    ]),
    ("香港", "明珠台", "Pearl.hk", [
        "http://122.152.202.33/s/81a8a44f/index.m3u8?id=23",
    ]),
    ("香港", "有線新聞台", "CableNews.hk", [
        "http://61.10.2.141/live_freedirect/freehd209_h.live/playlist.m3u8",
    ]),
    ("香港", "無線新聞台", "TVBNews.hk", [
        "https://h5cdn3.kylintv.tv/live/tvbnews_iphone.m3u8",
    ]),
    ("香港", "HOY TV", "HOYTV.hk", [
        "https://hoytv-live-stream.hoy.tv/ch77/index.m3u8",
    ]),
]

# Carson 實測不能看／沒聲音的線路，自動更新時一律剔除。
BLOCKED_URLS = {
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
    name = split_extinf(info)[2].strip().casefold()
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
    name = re.sub(r"\s*\(備用\d+\)$", "", name)
    if index:
        name += f" (備用{index})"
    return head + sep + name


def set_region(info, region):
    if re.search(r'group-title="[^"]*"', info):
        return re.sub(r'group-title="[^"]*"', f'group-title="{region}"', info)
    # Keep the EXTINF duration immediately after the colon.
    return re.sub(r'^(#EXTINF:[^ ,]+)', rf'\1 group-title="{region}"', info, count=1)



# 中国大陆频道简体中文名（按 tvg-id 对照，拼音/英文名改简体中文）
CN_NAME_MAP = {'ABNChina.us': 'ABN中国', 'AndoTV.cn': 'Ando TV', 'AngelTV.in': '天使电视中文', 'AnhuiTV.cn': '安徽卫视', 'AnshunComprehensiveNewsChannel.cn': '安顺综合新闻频道', 'BaichengTV.cn': '白城电视台', 'BeijingSatelliteTV.cn': '北京卫视', 'BingtuanSatelliteTV.cn': '兵团卫视', 'BreadTV.cn': 'Bread TV', 'BRTVKakuChildrensChannel.cn': '北京卡酷少儿', 'CCTVPlus1.cn': 'CCTV+1', 'CCTVPlus2.cn': 'CCTV+2', 'CCTV1.cn': 'CCTV-1综合', 'CCTV2.cn': 'CCTV-2财经', 'CCTV3.cn': 'CCTV-3综艺', 'CCTV4K.cn': 'CCTV-4K超高清', 'CCTV5Plus.cn': 'CCTV-5+体育赛事', 'CCTV6.cn': 'CCTV-6电影', 'CCTV7.cn': 'CCTV-7国防军事', 'CCTV8.cn': 'CCTV-8电视剧', 'CCTV8K.cn': 'CCTV-8K超高清', 'CCTV9.cn': 'CCTV-9纪录', 'CCTV10.cn': 'CCTV-10科教', 'CCTV11.cn': 'CCTV-11戏曲', 'CCTV12.cn': 'CCTV-12社会与法', 'CCTV13.cn': 'CCTV-13新闻', 'CCTV14.cn': 'CCTV-14少儿', 'CCTV15.cn': 'CCTV-15音乐', 'CCTV16.cn': 'CCTV-16奥林匹克', 'CCTV17.cn': 'CCTV-17农业农村', 'CCTVBilliards.cn': 'CCTV台球', 'CCTVCultureofQuality.cn': 'CCTV文化精品', 'CCTVGolfTennis.cn': 'CCTV高尔夫·网球', 'CCTVHealth.cn': 'CCTV卫生健康', 'CCTVNostalgiaTheater.cn': 'CCTV怀旧剧场', 'CCTVStormFootball.cn': 'CCTV风云足球', 'CCTVStormMusic.cn': 'CCTV风云音乐', 'CCTVStormTheater.cn': 'CCTV风云剧场', 'CCTVTheFirstTheater.cn': 'CCTV第一剧场', 'CCTVWeaponTechnology.cn': 'CCTV兵器科技', 'CCTVWomensFashion.cn': 'CCTV女性时尚', 'CCTVWorldGeography.cn': 'CCTV世界地理', 'CETV1.cn': '中国教育电视台1', 'CETV2.cn': '中国教育电视台2', 'CETV3.cn': '中国教育电视台3', 'ChaozhouPublicChannel.cn': '潮州公共频道', 'CHCAction.cn': 'CHC动作电影', 'CHCHomeTheater.cn': 'CHC家庭影院', 'ChifengComprehensiveNewsChanel.cn': '赤峰综合新闻频道', 'ChinaWeatherChannel.cn': '中国气象频道', 'ChuxiongNewsChannel.cn': '楚雄新闻频道', 'ChuzhouNewsChannel.cn': '滁州新闻频道', 'ChuzhouPublicChannel.cn': '滁州公共频道', 'ChuzhouScienceEducationChannel.cn': '滁州科教频道', 'CNDFilmDiscoveryChannel.cn': 'CND电影发现频道', 'CNDFilmMiddleSchoolChannel.cn': 'CND电影中学频道', 'DocumentaryHumanitiesChannel.cn': '人文纪录频道', 'DongguanComprehensiveNewsChannel.cn': '东莞综合新闻频道', 'DragonTVInternational.cn': '东方卫视国际频道', 'DunhuangTV.cn': '敦煌电视台', 'FengshangShoppingChannel.cn': '风尚购物频道', 'FujianChildrensChannel.cn': '福建少儿频道', 'FujianComprehensiveChannel.cn': '福建综合频道', 'FujianStraitsTV.cn': '海峡卫视', 'GoldenEagleCartoon.cn': '金鹰卡通', 'GuangdongSatelliteTV.cn': '广东卫视', 'GuangxiVarietyTravelChannel.cn': '广西综艺旅游频道', 'GuangzhouTV.cn': '广州电视台', 'GuizhouTV.cn': '贵州卫视', 'HarbinComprehensiveNewsChannel.cn': '哈尔滨综合新闻频道', 'HarbinMovieChannel.cn': '哈尔滨影视频道', 'HebeiTV.cn': '河北卫视', 'HebiNewsChannel.cn': '鹤壁新闻频道', 'HeilongjiangTV.cn': '黑龙江卫视', 'HezhengTV.cn': '和政电视台', 'HighChannelTV.cn': 'High Channel TV', 'HunanEconomyChannel.cn': '湖南经视频道', 'HunanEntertainmentChannel.cn': '湖南娱乐频道', 'HunanNewsChannel.cn': '湖南新闻频道', 'HunanPoliticsLawChannel.cn': '湖南政法频道', 'HunanTV.cn': '湖南卫视', 'HunanWomensChannel.cn': '湖南女性频道', 'JiangsuCityChannel.cn': '江苏城市频道', 'JiangsuEducationalChannel.cn': '江苏教育频道', 'JiangsuMovieChannel.cn': '江苏影视频道', 'JiangsuPublicNewsChannel.cn': '江苏公共·新闻频道', 'JiangsuSatelliteTV.cn': '江苏卫视', 'JiangsuSportsLeisureChannel.cn': '江苏体育休闲频道', 'JiangsuVarietyChannel.cn': '江苏综艺频道', 'JiangxiChildrensChannel.cn': '江西少儿频道', 'JiangxiCityChannel.cn': '江西都市频道', 'JiangxiEconomyLifeChannel.cn': '江西经济生活频道', 'JiangxiMovieChannel.cn': '江西影视频道', 'JiangxiPublicAgricultureChannel.cn': '江西公共·农业频道', 'JiangxiTV.cn': '江西卫视', 'JilinCityChannel.cn': '吉林都市频道', 'JilinLifestyleChannel.cn': '吉林生活频道', 'JilinMovieChannel.cn': '吉林影视频道', 'JilinRuralChannel.cn': '吉林乡村频道', 'JingmenComprehensiveNewsChannel.cn': '荆门综合新闻频道', 'JiuquanTVNewsComprehensiveChannel.cn': '酒泉新闻综合频道', 'KangbaTV.cn': '康巴卫视', 'LanzhouComprehensiveNewsChannel.cn': '兰州综合新闻频道', 'LanzhouCultureTourismChannel.cn': '兰州文化旅游频道', 'LiangshanTV.cn': '凉山电视台', 'LiaoningTV.cn': '辽宁卫视', 'NanchangNewsGeneralistChannel.cn': '南昌新闻综合频道', 'NeiMonggolTV2MongolianCultureChannel.cn': '内蒙古蒙古语文化频道', 'NeiMonggolTV.cn': '内蒙古卫视', 'NingxiaSatelliteChannel.cn': '宁夏卫视', 'PingxiangTVNewsChannel.cn': '萍乡新闻频道', 'QianjiangChannel.cn': '潜江频道', 'QinghaiTV.cn': '青海卫视', 'QTV1.cn': '青岛电视台1', 'QTV2.cn': '青岛电视台2', 'QTV3.cn': '青岛电视台3', 'QTV4.cn': '青岛电视台4', 'QTV5.cn': '青岛电视台5', 'QTV6.cn': '青岛电视台6', 'ShandongSatelliteTV.cn': '山东卫视', 'ShandongTV.cn': '山东电视台', 'ShandongTVAgriculturalScienceChannel.cn': '山东农科频道', 'ShandongTVChildrensChannel.cn': '山东少儿频道', 'ShandongTVLifeChannel.cn': '山东生活频道', 'ShandongTVQiluChannel.cn': '山东齐鲁频道', 'ShandongTVSportsChannel.cn': '山东体育频道', 'ShandongTVVarietyChannel.cn': '山东综艺频道', 'ShenzhenSatelliteTV.cn': '深圳卫视', 'ShuozhouNewsComprehensiveChannel.cn': '朔州新闻综合频道', 'SichuanSatelliteTV.cn': '四川卫视', 'SichuanTVWomenandChildrenChannel.cn': '四川妇女儿童频道', 'SipingTV.cn': '四平电视台', 'TianjinTV.cn': '天津卫视', 'TonghuaTV.cn': '通化电视台', 'TVBRICSChinese.cn': 'TV BRICS中文', 'VoATVChina.cn': '美国之音中文电视', 'XianBusinessInformationChannel.cn': '西安商务资讯频道', 'XianSilkRoadChannel.cn': '西安丝路频道', 'XiamenStarTVChina.cn': '厦门卫视', 'XinjiangTV1.cn': '新疆电视台1', 'XinjiangTV2.cn': '新疆电视台2', 'XinjiangTV3.cn': '新疆电视台3', 'XinjiangTV5.cn': '新疆电视台5', 'XinjiangTV8.cn': '新疆电视台8', 'XizangTVChinese.cn': '西藏卫视汉语频道', 'XizangTVTibetan.cn': '西藏卫视藏语频道', 'XuzhouEconomicLifeChannel.cn': '徐州经济生活频道', 'YanbianCineseComprehensiveChannel.cn': '延边汉语综合频道', 'YanbianSatelliteTV.cn': '延边卫视', 'YichangSanxiaGeneralChannel.cn': '宜昌三峡综合频道', 'YichangSanxiaTravelLifeChannel.cn': '宜昌三峡旅游生活频道', 'YouManCartoonChannel.cn': '优漫卡通', 'YunnanSatelliteTV.cn': '云南卫视', 'ZhejiangChildrensChannel.cn': '浙江少儿频道', 'ZhejiangEconomicChannel.cn': '浙江经济生活频道', 'ZhejiangEducationTechnologyChannel.cn': '浙江教育科技频道', 'ZhejiangInternationalChannel.cn': '浙江国际频道', 'ZhejiangMinshengLeisure.cn': '浙江民生休闲频道', 'ZhejiangSatelliteTV.cn': '浙江卫视'}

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
        quality = re.search(r"\((?:\d+[pi]|4K|8K)\)", name)
        suffix = f" {quality.group(0)}" if quality else ""
        if "[Geo-blocked]" in name:
            suffix += " [地区限制]" if region == "中国大陆" else " [地區限制]"
        if "[Not 24/7]" in name:
            suffix += " [非24小时]" if region == "中国大陆" else " [非24小時]"
        return head + sep + chinese + suffix
    if region in ("香港", "台灣", "澳門"):
        name = name.replace("[Geo-blocked]", "[地區限制]").replace(
            "[Not 24/7]", "[非24小時]"
        )
        info = head + sep + name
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
            (r"無線新聞|无线新闻|TVB.*[Nn]ews", 4),
            (r"^HOY TV", 5),
            (r"HOY International|Hong Kong International Business|HOY國際", 6),
            (r"HOY Infotainment|HOY資訊|HOY资讯|HOY78|有線新聞|有线新闻", 7),
            (r"RTHK|港台", 8),
        ]
        for pattern, rank in order:
            if re.search(pattern, name):
                return (0, rank)
        return (0, 9)
    return ({"台灣": 1, "澳門": 2, "中国大陆": 3, "美國": 4}.get(region, 5), 0)

def main():
    previous = parse_playlist(OUTPUT.read_text(encoding="utf-8-sig")) if OUTPUT.exists() else []
    groups = {}
    seen_urls = set()
    successful = 0
    failed_regions = set()
    max_sources = 4

    def add_entry(region, info, options, stream_url, front=False):
        if region not in SOURCES or stream_url in seen_urls or stream_url in BLOCKED_URLS:
            return
        if re.search(r'tvg-country="(?:JP|KR)"', info, re.IGNORECASE):
            return
        key = channel_key(info, region)
        group = groups.setdefault(key, [])
        if len(group) >= max_sources:
            return
        seen_urls.add(stream_url)
        # Some players split EXTINF on the first comma, so a user-agent
        # attribute (which contains commas) corrupts the channel name.
        # The #EXTVLCOPT option line still carries the user-agent.
        info = re.sub(r'\s+http-user-agent="[^"]*"', "", info)
        entry = (localize_name(set_region(info, region), region), options, stream_url)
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

    if successful == 0:
        raise RuntimeError("所有直播源下載失敗，保留舊播放列表")

    # Keep old channels from a region only when that region fails to update.
    for info, options, stream_url in previous:
        region_match = re.search(r'group-title="([^"]+)"', info)
        region = region_match.group(1) if region_match else None
        if region in failed_regions:
            add_entry(region, info, options, stream_url)

    playlist = ["#EXTM3U"]
    for (region, _key), entries in sorted(groups.items(), key=channel_rank):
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
