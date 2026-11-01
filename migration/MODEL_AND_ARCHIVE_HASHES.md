# Local model and archive verification (SHA-256)

Measured on 1 November 2026. These files are **not** automatically safe to
redistribute or present in a Git clone. Preserve them via a private,
rights-aware transfer and verify on the destination laptop with
`Get-FileHash -Algorithm SHA256 -LiteralPath '<path>'`.

| Relative path | Bytes | SHA-256 |
| --- | ---: | --- |
| `onionAI project/runs/segmentation/onion_size_v1/weights/best.pt` | 6006564 | `0B7A2EA493F468850955F8E98EA99BE67FC3130FA13B566D9825DCA676353461` |
| `onionAI project/runs/detect/runs/sih_v2/yolov8n_4class_balanced/weights/best.pt` | 6249130 | `7344675534659CD0816810C6BD6286B412647AB417396AAAC2D8713485CFB38E` |
| `onionAI project/plant_disease/classification/runs/cold_binary_research_v1/best_binary_research.pt` | 16344069 | `32F642730F2E8BD77BD12024D5E775A8FA49D6923C295BA432E99E3310C45136` |
| `onionAI project/plant_disease/classification/runs/cold_binary_research_v1/best_binary_research_calibrated.pt` | 16343871 | `8D6C1A9874AFE5FAC68E6AED087B05D2DEC1B597696A527CA7FD57465D56AA14` |
| `onionAI project/Onion detection.v1i.yolov8.zip` | 12954907 | `95101ACEE31E8F94D4F414183666153E27E654E9F94F0F6740E7CC5E5B6FD046` |
| `onionAI project/Onion Segmentation.v7-full.yolov11.zip` | 271760490 | `829097D4EA67B4B365EFD9DD20B8A280FB3194ABF2C4A9A9EC6E7E2231A02070` |
| `onionAI project/plant_disease/data/source/app_onion_disease.zip` | 73845672 | `A844D7486A5E9213AAA30D303CEE207BE9EA66A5988A376B1BD71B069250E077` |
| `onionAI project/plant_disease/data/source/school_onion_disease.zip` | 121595438 | `82636BFBD50485D73237A3490ADFD349B3938FC9023FD7501C5AF8EA83934A73` |

`ASSET_HASHES.csv` contains verified path, size and SHA-256 for all 41 locally
found model/archive assets (including historical epochs). The full local
path/size inventory is `LOCAL_INVENTORY.csv` (not published). This table
highlights active and research-baseline files plus primary original archives.
