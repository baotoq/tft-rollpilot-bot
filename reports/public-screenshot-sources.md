# Public TFT Mobile screenshot search

Reviewed December 13, 2026 for the English TFT Mobile baseline. Calibration requires uncropped 1280 × 720 originals from one release and set. Acceptance additionally needs at least 30 independently labeled shop images held out from calibration.

| Source | Observed result |
|---|---|
| [Riot Games mobile update](https://dtcl.vnggames.com/en-us/news/riot-games/teamfight-tactics-mobile-update/) | The official closed-beta shop image is 1228 × 636. |
| [GameK mobile closed-beta coverage](https://gamek.vn/trai-nghiem-dau-truong-chan-ly-mobile-da-du-de-tro-thanh-phien-ban-co-nhan-pham-hoan-hao-nhat-tren-di-dong-20200208123627236.chn) | The shop image is 1932 × 945. |
| [KINCIR mobile guide](https://kincir.com/game/5-tips-buat-main-teamfight-tactics-mobile/) | The published shop photo is 2048 × 899. Its metadata gives an original size of 2460 × 1080. |
| [QooApp mobile timeline](https://m-apps.qoo-app.com/en-US/app-timeline/9929) | A shop frame is 2340 × 1080. |
| [Roboflow TFT shop dataset](https://universe.roboflow.com/weplay-studio-bo8so/tft_champions_store/dataset/11) | The reviewed version explicitly crops the source images to the shop region. |

No reviewed source supplied a qualifying calibration or acceptance set. The image sizes above are from the publicly served image headers. The installed CLI, loaded with a generated test profile, returned exit status 2 and `wrong_resolution` for the original 1932 × 945 GameK beta image. This exercised input rejection. The repository contains no copies of these images. Recognition accuracy and latency on the supported game baseline remain unmeasured.
