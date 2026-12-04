# Changelog

鏈」鐩殑鎵€鏈夐噸瑕佸彉鏇撮兘璁板綍鍦ㄨ繖閲屻€傛牸寮忓弬鑰?[Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)锛?鐗堟湰鍙烽伒寰?[璇箟鍖栫増鏈琞(https://semver.org/lang/zh-CN/)銆?
## [1.4.1] - 2025-12-04

銆屾壘涓嶅埌涓嶇瓑浜庢病瑁呫€嶁€斺€?杩欎竴鐗堝彧鏀逛竴浠朵簨锛?*鍏骇鍥為€€鍏ㄨ惤绌烘椂锛屽厛闂矾寰勶紝涓嶅厛鍔濊**銆?
涔嬪墠鐨?`閫€鍑虹爜 3` 涓€寰嬫墦鍗?`DOWNLOAD_HINT`锛堛€屼笁涓€夋嫨锛屾寜椤哄簭璇曘€? winget/scoop/brew锛夛紝
浜庢槸鏈€甯歌鐨勬儏褰⑩€斺€旂敤鎴锋妸缁胯壊鐗堣В鍘嬪湪 `E:\` 鎴?U 鐩樹笂锛屾濂借惤鍦ㄥ叚绾т箣澶栤€斺€?琚綋鎴愩€屾病瑁呫€嶏紝AI 涓€涓婃潵灏卞姖浜洪噸鏂拌涓€涓€傝浜嗕篃鐧借锛岀湡姝ｇ殑闂鏄矾寰勬病鍛婅瘔瀹冦€?
### 鍙樻洿

- **閫€鍑虹爜 3 鐨勮涔変粠銆屾病瑁呫€嶆敼鎴愩€屾病瀹氫綅鍒般€?*銆傞粯璁よ緭鍑?`ASK_HINT`锛?
  > 鑷姩鎵句簡涓€鍦堟病瀹氫綅鍒?Gopeed锛堣繘绋嬨€佹敞鍐岃〃銆丳ATH銆佸父瑙佽矾寰勩€佹祬灞傛壂鎻忛兘璇曡繃浜嗭級銆?  > 浣犵殑 Gopeed 瑁呭湪鍝釜鐩綍锛熸垨鑰呬綘鏄粠鍝釜鍦板潃涓嬭浇鐨勶紵
  > 鎶婇偅涓矾寰?/ 閾炬帴鍙戞垜锛屾垜鐩存帴鎺ヤ笂鍘汇€?
- **`--assume-not-installed`**锛氬彧鏈夌敤鎴锋槑璇淬€屾垜娌¤ / 浣犲府鎴戣銆嶆椂鎵嶅姞杩欎釜鍙傛暟锛?  鎷垮埌鏃х殑 `DOWNLOAD_HINT`锛堝惈 winget / scoop / brew / 渚挎惡鐗堥摼鎺ワ級銆?- **`--json` 鐨?reason 鍒嗘垚 `need-path` 涓?`not-installed`**锛屽苟鏂板 `ask` 瀛楁
  锛堢洿鎺ュ氨鏄鍙戠敤鎴风殑閭ｆ璇濓級涓?`retry` 瀛楁锛堟嬁鍒拌矾寰勫悗璇ヨ窇鐨勫懡浠わ級锛?  璁?agent 涓嶇敤鑷繁鎷煎瓧绗︿覆銆?- 鐢ㄦ埛缁欑殑涓夌被鍥炵瓟鍚勬湁鎺ユ硶锛屽啓杩?`ASK_HINT` 鐨勮〃閲岋細瀹夎鐩綍 鈫?`--exe "<鐩綍>"`
  锛堣剼鏈嚜宸辨壘 exe锛夈€乪xe 鍏ㄨ矾寰?鈫?`--exe "<...gopeed.exe>"`銆佷笅杞介摼鎺?鈫?  鍏堜笅涓嬫潵瑙ｅ帇鍐?`--exe`銆傛帴涓婂悗鐢?`setx GOPEED_HOME` 鍥哄寲锛屼笅娆℃潵婧愭樉绀?`env`銆?
### 璇存槑

瀹氫綅閫昏緫銆佸惎鍔ㄩ€昏緫銆丮CP 寮€鍏炽€?4 涓绾跨敤渚嬪叏閮ㄦ湭鍔?鈥斺€?琛屼负涓?1.4.0 涓€鑷达紝
鍙湁銆屾壘涓嶅埌銆嶉偅涓€鍒昏鐨勮瘽鍙樹簡銆?
## [1.4.0] - 2025-12-04

銆屽畠涓嶅彧鏄釜涓嬫ā鍨嬬殑宸ュ叿銆嶁€斺€?杩欎竴鐗堜富瑕佹敼鐨勬槸**瀹冧粈涔堟椂鍊欒琚兂璧锋潵**锛?椤哄甫琛ヤ簡涓€涓笅绉嶅瓙鏃剁粫涓嶅紑鐨勫紑鍏炽€?
涔嬪墠鐨?description 鍐欑殑鏄€岀敤鏈満 Gopeed 褰撲笅杞藉櫒鈥︹€﹀苟浠庨瓟濉旂ぞ鍖烘媺妯″瀷銆嶏紝
缁撴灉鍙湁鏄庣‘璇翠簡銆実opeed銆嶆垨銆岄瓟濉?ModelScope銆嶇殑鍦烘櫙鎵嶄細鍛戒腑銆傜敤鎴疯
銆屽府鎴戜笅涓數褰便€嶃€屼笅杩欎釜纾佸姏銆嶃€屼笅涓?Windows 闀滃儚銆嶆椂锛孉I 鏍规湰鎯充笉璧疯繖涓?skill 瀛樺湪锛岃浆澶村幓鍐?`requests` 寰幆鎴栬€呰鐢ㄦ埛鑷繁鐐规祻瑙堝櫒銆?
### 鍙樻洿

- **description 閲嶅啓涓恒€岄粯璁や笅杞藉櫒銆嶅畾浣?*銆傝Е鍙戣瘝浠?5 鏉℃墿鍒拌鐩栧叏閮ㄤ笅杞?  鎰忓浘锛氫笅杞?涓嬩釜/甯垜涓?鎴戣涓?寮勪笅鏉?瀛樺埌鏈湴/鎷変笅鏉?鎵掍笅鏉ワ紝浠ュ強褰辫
  锛堢數褰?鐢佃鍓?鐣墽/鍔ㄦ极/缁艰壓/绾綍鐗囷級銆侀煶涔愶紙涓撹緫/鏃犳崯/MV锛夈€佽蒋浠跺畨瑁呭寘銆?  娓告垙銆両SO 绯荤粺闀滃儚銆佺數瀛愪功/PDF銆佹暟鎹泦銆丄I 妯″瀷锛坓guf/safetensors/ckpt/
  onnx锛夈€佺綉鐩樼洿閾俱€丠TTP/FTP 鐩撮摼銆佺鍔?magnet銆丅T 绉嶅瓙 .torrent銆乪d2k銆?  涓嫳鍙岃閮藉啓浜嗭紙download / grab this / fetch this file / pull this repo锛夈€?  鏈熬鍔犱簡涓€鍙ュ弽鍚戠害鏉燂細銆屼笉瑕佽嚜宸卞啓 requests/fetch 寰幆銆佷笉瑕佺敤 curl -O
  鍗曟祦纭媺銆佷笉瑕佽鐢ㄦ埛鎵嬪姩鍘绘祻瑙堝櫒鐐逛笅杞姐€嶃€?- **SKILL.md 鏂板銆屼粈涔堣璧拌繖閲屻€嶇被鍨嬭〃**锛? 绫伙紝鍚奖瑙?闊充箰/娓告垙/绯荤粺闀滃儚锛夛紝
  骞跺啓鏄庡敮涓€涓嶈蛋鐨勪袱绉嶆儏鍐碉細闇€瑕佺櫥褰曟€?楠岃瘉鐮佺殑椤甸潰銆佸嚑 KB 鐨勭函鏂囨湰銆?- **鏂板绗?5 鏉￠搧寰嬶細鐢ㄦ埛鍙粰鐗囧悕/姝屽悕/杞欢鍚嶆椂锛屽厛鍘绘壘閾炬帴锛屼笉瑕佺┖鎵嬮棶銆?*
  褰辫鎸夈€岀墖鍚?+ 骞翠唤 + 鍒嗚鲸鐜?+ 纾佸姏銆嶆悳 BT 绱㈠紩绔欐寫鍋氱澶氱殑锛涜蒋浠?闀滃儚鍘?  瀹樼綉鎴?GitHub Releases 鎷跨洿閾撅紝涓嶇敤绗笁鏂归噸鎵撳寘锛涙ā鍨嬭蛋 HF LFS 鐩撮摼鎴栭瓟濉斻€?  纭疄鎵句笉鍒版墠鍥炴姤銆屾病鎵惧埌鍙笅鐨勬簮銆嶏紝骞惰鏄庤瘯杩囧摢浜涘叧閿瘝銆?- **README 棣栨鏀规垚銆岃 AI 鎶婁笅杞戒氦缁欐湰鏈?Gopeed銆?*锛岃ˉ銆岃兘涓嬩粈涔堛€? 琛岃〃
  鍜屻€屽彧缁欎簡鐗囧悕娌＄粰閾炬帴鎬庝箞鍔炪€嶄竴鑺傘€?- `pyproject.toml` description/keywords 鍚屾鏀惧锛堝姞 magnet銆乼orrent銆?  huggingface銆乵ovies銆乮so銆乧laude銆乧ursor銆亀indsurf锛夈€?
### 璇存槑

瀹氫綅銆佸紑 MCP銆侀€€鍑虹爜璇箟銆?4 涓绾跨敤渚嬨€丆I 鍏ㄩ儴鏈姩 鈥斺€?琛屼负涓?1.3.0 涓€鑷淬€?
### 鏂板

- **`gopeed_dl.py create --select 0,2,5`**銆備笅绉嶅瓙/纾佸姏鏃舵渶甯歌鐨勯渶姹傛槸
  銆屽彧瑕佹鐗囷紝涓嶈鏍风墖鍜?NFO銆嶏紝鑰?`opts.selectFiles` 涔嬪墠鍙兘鎵嬫悡 JSON銆?  鐜板湪浼犻€楀彿鍒嗛殧鐨勭储寮曪紙鏉ヨ嚜 `resolve` 杈撳嚭閲岀殑 `files[].index`锛夊嵆鍙細

  ```bash
  python scripts/gopeed_dl.py resolve "magnet:?xt=urn:btih:..."
  python scripts/gopeed_dl.py create "magnet:?xt=urn:btih:..." --select 0,2,5
  ```

  绱㈠紩鍐欓敊锛堥潪鏁存暟锛変細鍦ㄥ缓浠诲姟鍓嶅氨杩斿洖 1锛屼笉浼氬彂涓€涓敞瀹氳 schema 鎷掔殑璇锋眰銆?
- **SKILL.md 鏂板 3d 鑺傘€屽彧缁欎簡鍚嶅瓧锛屾病缁欓摼鎺ャ€?*銆傝繖鏄渶甯哥敤鐨勫叆鍙ｏ紝涔嬪墠
  娌″啓鎬庝箞鎵炬簮銆傜幇鍦ㄧ粰浜嗭細褰辫/闊充箰鐨勬悳绱㈠叧閿瘝缁勫悎涓庢寫閫夊師鍒欙紙鍋氱鏁颁紭鍏堛€?  鏁村鍖呬紭鍏堛€乣涓瓧`/`鍥界菠鍙岃` 鎬庝箞鍐欒繘鍏抽敭璇嶏級銆佽蒋浠?闀滃儚鍙粠瀹樻柟鍙戝竷椤?  鎷跨洿閾俱€丟itHub Releases 鐢?API 鍙?`browser_download_url`銆丠uggingFace 鐨?  `resolve/main` 鐩撮摼涓?`hf-mirror.com` 闀滃儚銆傛渶鍚庝竴鏉＄‖绾︽潫锛?*鎵句笉鍒板氨璇?  鎵句笉鍒帮紝涓嶈缂栫鍔涘搱甯?*鈥斺€旀棤鏁堝搱甯屼細寤哄嚭姘歌繙 0% 鐨勪换鍔°€?
- **README 鍔犮€岃杩欎簺璇濆畠灏变細鍔ㄣ€嶈Е鍙戣瘝瀵圭収琛?*锛屾妸 `description` 閲岀殑
  10 绫昏Е鍙戣瘝鎽婂紑缁欎汉鐪嬨€?
## [1.3.0] - 2025-12-04

銆屽埆鎶婂け璐ヤ吉瑁呮垚鎴愬姛銆嶁€斺€?杩欎竴鐗堜笓娌讳袱绫婚棶棰橈細涓€绉嶄細璁╀綘浠ヤ负涓嬭浇寮€濮嬩簡锛?鍏跺疄涓€涓枃浠堕兘娌″姩锛涘彟涓€绉嶄細鍦ㄤ綘鏀逛簡涓鍙ｄ箣鍚庣獊鐒惰繛涓嶄笂锛屾姤閿欎俊鎭繕瀹屽叏
鎸囬敊鏂瑰悜銆?
### 淇

- **鎺㈡祴浼氭薄鏌撴寮忕殑 MCP session锛堟渶涓ラ噸锛?*銆俙probe()` 姣忚瘯涓€涓鍙ｏ紝閮戒細
  浠庡搷搴斿ご閲屾嬁鍒伴偅涓鍙ｇ殑 `Mcp-Session-Id` 骞跺瓨杩涙ā鍧楃骇鍙橀噺銆傛帰娴嬬殑鏈€鍚庝竴涓?  绔彛寰€寰€鏄敊鐨勶紝瀹冪暀涓嬬殑 session 瑕嗙洊鎺夌湡姝ｅ湪鐢ㄧ殑閭ｄ釜锛屼箣鍚庢瘡娆?  `tools/call` 閮藉甫閿?id 鈫?`HTTP Error 400: Bad Request`锛岃€屾姤閿欓噷娌℃湁涓€涓瓧
  鎻愬埌 session銆傜幇鍦?`rpc()` 鍔犱簡 `store_session` 鍙傛暟锛宍probe()` 浼?`False`銆?- **session 杩囨湡鍚庢棤娉曡嚜鎰?*銆傛柊澧?`reset_session()` 涓?`ensure_session()`锛?  `call_tool()` 閬囧埌 400 / 404 鏃跺厛閲嶇疆鍐嶈ˉ涓€娆?initialize 鎻℃墜閲嶈瘯锛岃€屼笉鏄?  涓€寰嬮噸鏂版壂绔彛锛堟壂瀹岃繕鏄敊鐨勶級銆傜鐐瑰け鏁堬紙`URLError` 绛夛級鎵嶈蛋閲嶆柊鍙戠幇銆?- **`stop()` 鍦?Linux / macOS 涓婃槸鐩存帴 SIGKILL**銆侴opeed 鐢?bbolt 瀛樹换鍔★紝
  纭潃浼氱暀涓嬫湭鎻愪氦浜嬪姟锛屼笅娆″惎鍔ㄥ彲鑳戒涪閰嶇疆銆傜幇鍦ㄥ厛 SIGTERM锛?5 绉掓病閫€鎵?  SIGKILL锛沇indows 鐨?`taskkill` 琛ヤ簡 `/T` 杩炲瓙杩涚▼涓€璧锋敹銆?- **`configured_ports` 婕忔帀闈?loopback 鐨勭粦瀹氬湴鍧€**銆傚湪 GUI 閲屽嬀浜嗐€屽厑璁稿眬鍩熺綉
  璁块棶銆嶅悗 `address` 浼氬彉鎴?`0.0.0.0:9999`锛屾棫姝ｅ垯鍙 `127.0.0.1`锛屽€欓€夌鍙?  鍒楄〃鐩存帴绌烘帀銆傜幇鍦ㄤ篃璁?`0.0.0.0` / `localhost` / `[::1]`銆?- **榄斿鍒嗘敮鍥為€€鍙敼浜嗕竴鍗婏紙闅愯斀锛?*銆俙list_files()` 鍐呴儴浼氭妸 `master` 鍥為€€鎴?  `main`锛屼絾涓嬭浇 URL 鐢ㄧ殑鏄皟鐢ㄦ柟浼犺繘鏉ョ殑 `rev` 鈥斺€?娓呭崟鏉ヨ嚜 `main`銆乁RL 鎸囧悜
  `master`锛屼簬鏄瘡涓枃浠堕兘 404锛岃€?*寤轰换鍔″叏閮ㄦ垚鍔?*锛岀湅璧锋潵鍍忓湪涓嬭浇銆?  鏂板 `resolve_rev()`锛屽湪 `main()` 閲屽厛鎶婂垎鏀畾姝伙紝鍒楃洰褰曞拰鎷?URL 鐢ㄥ悓涓€涓€?- **`gopeed_dl.py create` 寤轰换鍔¤ schema 鎷掔粷浠?exit 0**銆傜幇鍦ㄨ繑鍥?1锛?  鎵归噺鑴氭湰 / CI 涓嶄細鍐嶆妸銆屾病寤烘垚銆嶅綋鎴愩€屽缓鎴愪簡銆嶃€?- **榄斿 files API 鎾?429 灏辨暣涓腑鏂?*銆俙_get_json()` 鍔犳寚鏁伴€€閬匡紙429 / 5xx /
  鐬椂缃戠粶閿欒閲嶈瘯 2 娆★級锛岄€掑綊鍒楀嚑鍗佷釜瀛愮洰褰曟椂涓嶅啀涓€鎾炲氨姝汇€?- `gopeed_dl.py` / `gopeed_modelscope.py` 鎵撳嵃浠诲姟 id 鏀圭敤 `gc.task_id()`锛?  鎷夸笉鍒版椂鎵?`-` 鑰屼笉鏄?`None`銆?
### 鍙樻洿

- `version()` 浠?`1.2.0` 鈫?`1.3.0`銆?- 娴嬭瘯浠?41 涓鍔犲埌 44 涓紙琛ヤ簡閫氶厤缁戝畾鍦板潃銆乣localhost` / IPv6 鍥炵幆涓ゆ潯
  `configured_ports` 鍥炲綊锛屼互鍙?macOS `.app` 鍖呰矾寰勪竴鏉★級銆?- 鏂板 `tests/simulate_posix.py`锛氬湪 Windows 涓婃妸 `IS_WIN` / `IS_MAC` 鏀规垚
  `False` 鍐嶈窇鍚屼竴鎵圭敤渚嬶紝`--both` 浼氭妸 Linux 鍜?macOS 涓や釜鍒嗘敮閮借窇涓€閬嶃€?  璧峰洜鏄?v1.3.0 鎺ㄤ笂鍘讳箣鍚?CI 鐨?6 涓?Windows job 鍏ㄧ豢銆? 涓?ubuntu/macos job
  鍏ㄧ孩 鈥斺€?涓€鏉℃祴璇曞啓姝讳簡 `gopeed.exe`锛岃€?`_exe_names()` 鍦?POSIX 涓婅繑鍥?  `gopeed`銆傛湰鍦拌窇杩欎釜鑴氭湰灏辫兘鎻愬墠鍙戠幇锛屼笉鐢ㄧ瓑 CI銆?- CI 鍔?`concurrency`锛坄group: ci-${{ github.ref }}`, `cancel-in-progress: true`锛夈€?  杩炴帹涓や釜 commit 灏卞爢浜?26 涓?job锛宺unner 绱у紶鏃惰鎺掑緢涔呫€?
## [1.2.0] - 2025-12-04

銆岃兘璇佹槑鑷繁娌″潖銆嶁€斺€?琛ョ绾挎祴璇曘€丆I 鍜屼笁骞冲彴鐭╅樀銆備笂涓€鐗堜慨浜嗕竴鍫嗛潤榛樺け璐ワ紝
浣嗘病鏈変换浣曚笢瑗胯兘闃叉瀹冧滑鍥炴潵銆?
### 鏂板

- **41 涓绾垮崟鍏冩祴璇?*锛坄tests/test_common.py`锛夈€備笉杩炵綉銆佷笉闇€瑕佽 Gopeed锛?  0.36 绉掕窇瀹屻€傝鐩?`_parse_body`锛圝SON / SSE / 澶氫簨浠?/ `[DONE]` / 娉ㄩ噴琛?/
  ctype 璇磋皫 / 鍨冨溇杈撳叆锛夈€乣task_id`銆乣is_error_result`銆乣inner`銆?  `fmt_progress`銆乣task_name`銆乣configured_ports`锛堝惈銆屽彧璇绘枃浠跺ご銆嶇殑鍥炲綊
  鏂█锛夈€乣_normalize`銆乣_looks_like_home`銆乣port_open`銆乣version`銆?- **`tests/run.py`**锛氬甫鎽樿鐨勬祴璇曞叆鍙ｃ€傛敮鎸佽８绫诲悕锛坄python tests/run.py
  TestParseBody`锛夛紝涓嶇敤鍐?`test_common.TestParseBody`銆?- **GitHub Actions CI**锛坄.github/workflows/ci.yml`锛夛細Ubuntu / Windows / macOS
  脳 Python 3.10 / 3.11 / 3.12 / 3.13 鍏?12 涓粍鍚堣窇娴嬭瘯锛屽鍔?ruff lint +
  format 妫€鏌ワ紝浠ュ強**鐗堟湰鍙蜂竴鑷存€ф鏌?*锛坄pyproject.toml` 涓?  `gopeed_common.version()` 涓嶄竴鑷村氨绾級銆?- **`pyproject.toml`**锛氶」鐩厓鏁版嵁銆乺uff 閰嶇疆銆乸ytest 閰嶇疆銆傚埢鎰忎繚鎸?  `dependencies = []` 鈥斺€?skill 涓嶈瑕佹眰鐢ㄦ埛瑁呭寘銆?- 鍏ㄤ粨杩囦竴娆?`ruff format`锛?2 涓枃浠剁粺涓€椋庢牸锛沗ruff check` 闆跺憡璀︺€?
### 淇

- **`configured_ports` 鐨?8 MiB 鎵弿绐楀彛娌℃湁娴嬭瘯**锛氳ˉ浜?  `test_large_file_only_head_read` 鈥斺€?鍦ㄦ枃浠跺熬閮?9 MiB 涔嬪悗濉炰竴涓鍙ｏ紝
  鏂█瀹冭涓嶅埌銆傝繖鏉℃祴璇曚竴鏃︾孩锛岃鏄庢湁浜烘妸銆屽彧璇诲ご閮ㄣ€嶆敼鍥炰簡鏁翠唤璇汇€?- `tests/run.py` 瑁哥被鍚嶄細 `ModuleNotFoundError`锛屽凡鍔?`_resolve()`銆?- `gopeed_enable_api.py` 鐨?`raise RuntimeError` 琛?`from None`锛岄伩鍏?  JSON 瑙ｆ瀽鏍堟妸鐪熸鐨勯敊鍥犳饭鎺夈€?
### 鍙樻洿

- `version()` 浠?`1.1.0` 鈫?`1.2.0`銆?
## [1.1.0] - 2025-12-04

銆岃嚜鍔ㄦ壘闂銆嶇涓€杞細閫氳鍏ㄩ儴鑴氭湰锛屼慨鎺変細**闈欓粯鍑洪敊**鎴?*鐧界儳鐢ㄦ埛鏃堕棿**鐨勭己闄枫€?娌℃湁鏂板鍔熻兘锛屽彧鏄宸叉湁鐨勪笁涓€岃嚜鍔ㄣ€嶇湡鐨勮嚜鍔ㄣ€?
### 淇

- **MCP 鍝嶅簲鏄?SSE 鏃剁洿鎺ュ穿** 鈥?`gopeed_common.rpc()` 鎶婃暣涓搷搴斾綋
  `json.loads()`锛岄亣鍒?`event: message\ndata: {...}` 鎶?`JSONDecodeError`銆?  鏂板 `_parse_body(raw, ctype)`锛氬厛璇曟暣浣?JSON锛屽け璐ュ垯閫愯鎶?`data:` 鍙栫涓€鏉?  鍚?`result`/`error` 鐨?dict锛屾渶鍚庡厹搴曟暣娈点€?- **`Mcp-Session-Id` 浠庝笉鍥炲甫** 鈥?streamable-http 鏈嶅姟绔笅鍙戜細璇濆ご鍚庯紝鍚庣画
  璇锋眰蹇呴』鍥炲甫锛屽惁鍒欏伐鍏疯皟鐢ㄨ鎷掋€傛柊澧炴ā鍧楃骇 `_SESSION_ID`锛宍rpc()` 鑷姩璇诲啓锛?  `probe()` 鐢?`session=""` 寮哄埗涓嶇户鎵裤€傝ˉ `PROTOCOL_VERSION = "2025-06-18"`銆?- **`--exe` 浼犲畨瑁呯洰褰曟椂闈欓粯澶辨晥** 鈥?鏃т唬鐮佸彧璁?`is_file()`锛屼紶鐩綍鐩存帴閫€鍥?  鑷姩鎺㈡祴锛岀湅璧锋潵鍍忓弬鏁版病鐢熸晥銆傛柊澧?`_apply_exe_arg()`锛氭槸鐩綍灏卞湪閲岄潰鎵?  `_exe_names()` 閲岀殑鍙墽琛屾枃浠讹紱閮戒笉鏄垯鎵?`[warn]` 璇存槑缁х画鐢ㄦ帰娴嬬粨鏋溿€?- **ModelScope 寤轰换鍔″け璐ヨ褰撴垚鎴愬姛** 鈥?鏃т唬鐮?  `tid = res.get("id") or res.get("taskId") or "?"` 浼氭妸
  `{"_text": "validating ..."}` 鎵撴垚 `?  xxx`锛岀敤鎴蜂互涓哄缓濂戒簡銆傛敼涓哄厛
  `is_error_result()` 鍒ゅけ璐ャ€佹敹杩?`failed` 鍒楄〃鎵?`鎷掔粷 {path}: {msg}`锛?  鏀跺熬鎶?`宸插缓 N/M` 涓庡け璐ユ竻鍗曘€?- **`token` 琚鐩栨垚绌轰覆** 鈥?`enable_api` 鐨?`target` 閲岀‖缂栫爜 `"token": ""`锛?  浼氭妸鐢ㄦ埛宸茶鐨?API token 娓呮帀銆傛敼涓?`{**cur, **target}` 鍐?  `setdefault("token", "")`锛屽彧鍦ㄥ師鏈病鏈夋椂琛ョ┖銆?- **ModelScope 鐩綍杞摼瀵艰嚧鏃犻檺閫掑綊** 鈥?`list_files()` 鍔?`_visited` 闆嗗悎闃茬幆銆?- **榛樿鍒嗘敮涓嶆槸 `master` 鐨勪粨搴撶洿鎺?404** 鈥?`list_files()` 鍦?  `depth == 0 and rev == "master"` 鏃惰嚜鍔ㄦ敼 `main` 閲嶈瘯涓€娆★紝骞舵墦 `[info]`銆?
### 鏀硅繘

- **绔偣涓嶅彲鐢ㄦ椂鍙嚜鍔ㄥ紑鍚?* 鈥?`gopeed_bootstrap.py` 鏂板 `--auto-enable`
  锛堥厤鍚?`--port`锛岄粯璁?9999锛夈€傝繘绋嬪唴鐩存帴 `GET/PUT /api/v1/config` 鎵撳紑
  `enable` + `mcpEnable`锛孯EST 瀹屽叏涓嶉€氭墠璧?hive/db 鏂囦欢灞傚厹搴曪紝鐒跺悗
  `stop 鈫?start 鈫?閲嶆柊鎺㈡祴`銆傛棫鐗堝彧鎵撳嵃銆岃璺戝彟涓€涓剼鏈€嶃€?- **`--show` 鍦?REST 涓嶅彲杈炬椂涓嶅啀鐩存帴澶辫触** 鈥?鏀逛负浠?hive/db 姝ｅ垯鎶?  `"api":{...}` 鍙灞曠ず銆?- **绔彛鍐茬獊棰勬** 鈥?`enable_api` 鏂板 `port_taken(port, exclude_self=True)`锛?  鐩爣绔彛琚埆浜哄崰鏃堕€€鍑虹爜 **5** 骞舵彁绀?`--port 19999`锛堟敼鍒拌鍗犵鍙ｄ細璁?  Gopeed 閲嶅惎鍚庣洃鍚け璐ワ紝姣斾笉鏀规洿绯燂級銆?- **`locate()` 鍔犵紦瀛?* 鈥?`discover()` 姣忔閮戒細璋冨畠锛屾渶鍚庝竴绾ф祬灞傛壂鎻忔槸纾佺洏
  IO銆傛柊澧炴ā鍧楃骇 `_LOCATE_CACHE`锛岀鍚嶆敼 `locate(force=False)`銆?- **鐜鍙橀噺鎻愬埌鎺㈡祴閾鹃浣?* 鈥?鏂板 `_from_env()`锛岄『搴忓彉涓?  `env 鈫?process 鈫?registry 鈫?PATH 鈫?known-path 鈫?scan`锛堟棫鐗堢幆澧冨彉閲忔贩鍦?  `_candidate_dirs()` 閲岋紝浼樺厛绾ц process 鍘嬭繃锛夈€?- **`configured_ports()` 鍙鏂囦欢澶?8 MiB** 鈥?鏃х増鏁翠唤 `read_bytes()`锛屼换鍔″
  鏃?`gopeed.db` 涓婄櫨 MB锛屾瘡娆?discover 鍗″嚑绉掋€傜幇鍦?`MAX_SCAN = 8 << 20`銆?- **`call_tool()` 鍔犱竴娆￠噸璇?* 鈥?绗竴娆″け璐ュ氨 `endpoint(force=True)` 閲嶆柊鍙戠幇
  绔偣鍐嶈瘯锛屼笉鍐嶆妸銆岃繛涓嶄笂銆嶇洿鎺ョ敥缁欑敤鎴枫€?- **娴呭眰鎵弿鏀剁獎** 鈥?鐩樼 `CDEFGH` 鈫?`DEFGH` + `Path.home()`锛圕 鐩?3 灞傚叏鎵湪
  鏈烘鐩樹笂瑕佸嚑鍗佺锛夛紱璺宠繃 `.cache / __pycache__ / site-packages / .venv / venv`銆?- **`powershell` 涓?`pwsh` 閮借瘯** 鈥?鏂板 `_ps(script, timeout)`锛屽彧瑁呬簡
  PowerShell 7 鐨勬満鍣ㄦ棫浠ｇ爜浼氱洿鎺ュけ璐ャ€?- **Windows GBK 鎺у埗鍙颁笉鍐?`UnicodeEncodeError`** 鈥?鏂板
  `_ensure_utf8_stdout()`锛屾ā鍧楀鍏ユ椂 `reconfigure(encoding="utf-8",
  errors="replace")`銆?- 鏂板 `task_id()` / `is_error_result()` / `version()` 涓変釜宸ュ叿鍑芥暟锛?  `gopeed_bootstrap.py` 鏀寔 `--version`銆?- 寮傚父鎹曡幏浠?`except Exception` 鏀剁獎涓?  `(urllib.error.URLError, OSError, RuntimeError)` 绛夊叿浣撶被鍨嬨€?
### 楠岃瘉

鏈満锛圵indows 11 / Python 3.12.10 / Gopeed 2.0.0锛夊疄璺戯細

```
python scripts\gopeed_bootstrap.py      鈫?exit 0锛孧CP http://127.0.0.1:9999/mcp
python scripts\gopeed_bootstrap.py --version 鈫?gopeed-skill 1.1.0
python scripts\gopeed_enable_api.py --show   鈫?enable/mcpEnable 鍧?true锛岀鐐瑰彲鐢?python scripts\gopeed_dl.py check            鈫?OK gopeed 2.0.0 tools=10
python scripts\gopeed_modelscope.py Qwen/Qwen3-0.6B --dry-run 鈫?6 鏂囦欢锛宑onn 鍒嗘。姝ｇ‘
```

7 涓剼鏈叏閮?`py_compile` 閫氳繃銆?
## [1.0.0] - 2025-12-04

棣栨鍙戝竷銆?
### 鏂板

- `SKILL.md`锛氱粰 AI 鏅鸿兘浣撹鐨勬搷浣滄墜鍐屻€備笁涓€岃嚜鍔ㄣ€嶏紙瀹氫綅 / 娌¤鎵嶉棶 /
  寮€ MCP锛? 榄斿绀惧尯鏁翠粨涓嬭浇 + 淇琛ㄣ€?- `scripts/gopeed_common.py`锛氬畾浣嶅畨瑁呫€佸惎鍋滆繘绋嬨€佺鍙ｅ彂鐜般€丣SON-RPC 灏佽銆?- `scripts/gopeed_bootstrap.py`锛氫竴鏉″懡浠や粠銆屼笉鐭ラ亾鍦ㄥ摢銆嶅埌銆孧CP 鍙皟鐢ㄣ€嶃€?- `scripts/gopeed_enable_api.py`锛氬紑 `api.enable` + `api.mcpEnable`
  锛圧EST 浼樺厛锛屾敼 hive/db 鍏滃簳涓斿己鍒跺浠斤級銆?- `scripts/gopeed_mcp_register.py`锛氭敞鍐岃繘 dsh / Claude Code / Claude Desktop /
  Cursor / VS Code銆?- `scripts/gopeed_dl.py`锛欳LI 瀹㈡埛绔紙check / list / resolve / create / status /
  speed / pause / resume / delete / wait锛夈€?- `scripts/gopeed_modelscope.py`锛氶瓟濉旂ぞ鍖烘暣浠撲笅杞斤紙閫掑綊鍒楁枃浠躲€佹寜澶у皬璋冭繛鎺?  鏁般€佽烦杩囧凡瀛樺湪銆乣--dry-run` 棰勪及锛夈€?- 閫€鍑虹爜绾﹀畾锛歚0` 鍙敤 / `2` 鍦ㄨ窇浣?MCP 娌″紑 / `3` **娌¤** / `4` 鎺笉鍒扮鐐广€?
[1.4.0]: https://github.com/ikunkun3/gopeed-download-skill/compare/v1.3.0...v1.4.0
[1.4.1]: https://github.com/ikunkun3/gopeed-download-skill/compare/v1.4.0...v1.4.1
[1.3.0]: https://github.com/ikunkun3/gopeed-download-skill/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/ikunkun3/gopeed-download-skill/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/ikunkun3/gopeed-download-skill/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/ikunkun3/gopeed-download-skill/releases/tag/v1.0.0
