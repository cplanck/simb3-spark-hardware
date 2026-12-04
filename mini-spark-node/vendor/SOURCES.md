# Vendor models

Manufacturer CAD, used for the fit check and the renders (and placed in
`mini_spark_assembly.step`). `cache/` holds STL tessellations made by
`mini_spark.py` the first time it runs; delete it to rebuild.

| File | Part | Source | Notes |
|---|---|---|---|
| `heltec-wifi-lora-32-v4.step` | Heltec WiFi LoRa 32 V4 (board rev V4.3.1, vendor name `HTIT-WB32LAF_V4.3.1(1).step`) | Heltec's resource server, https://resource.heltec.cn/download/WiFi_LoRa_32_V4/3D/ | mm. PCB 51.69 x 25.4 x 1.56, top at z=0, USB-C on the -X short edge (sticks out ~1 mm). Mounting holes are 2.8 mm at 15.48 / 44.48 mm from the USB edge, +-7.0 mm. Pin headers hang below only (to z=-10). No OLED in the model (Cameron's board has none either). No licence stated. |
| `maxbotix-hrxl-maxsonar-wr-100-housing.step` | MaxBotix HRXL-MaxSonar-WR, standard "100" full-horn housing (vendor name `HRXL-MaxSonar-WR.STEP`, SolidWorks 2019 export) | MaxBotix MB7374 product page, "Product 3D Models", "100 Housing (Full Horn Housing)": https://www.maxbotix.com/products/mb7374 (file on their CDN: https://cdn.shopify.com/s/files/1/0550/8091/0899/files/HRXL-MaxSonar-WR.STEP) | The file is in cm; it loads in mm. Shared by the WR family, not MB7374-specific. Horn +Z, octagonal shoulder (34.8 across flats) from z=0 to ~7, thread 3/4"-14 NPS (models as ~25.4 OD; datasheet says 26.2) down to z=-14, pin strip to z=-20.3, horn mouth 44 mm at z=+51.07. Site terms of use only. |

Both downloads were checked by loading them with build123d and measuring
the bounding boxes; the raw downloads were not modified.
