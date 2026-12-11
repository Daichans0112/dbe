# 育成P0の暫定判断

製品 `dd66fea` のエンジンを抽出して検証。研究最新 `2171260` を確認した。実行ファイルは `tests/growth_p0_audit.py`。暫定候補は引き続きG＋軽度／通常。潜在生成・強度・戦力外の既定値を変更する根拠は得られていない。

## 初期能力と潜在能力

標準12球団32シード（9510–9541）の初期新人。方式ごとに野手384人・投手384人。下位は各方式・役割の初期平均能力の下位四分位96人。潜在平均と最高潜在軸の上位四分位は方式・役割別の閾値で、潜在が高い人数の方式間比較に共通の絶対値は使っていない。

| 役割 | 初期平均と潜在平均の相関 従来 → G | 下位96人で潜在平均が上位四分位 | 下位96人で最高潜在軸が上位四分位 |
|---|---:|---:|---:|
| 野手 | .624 → .304 | 11 → 15 | 13 → 16 |
| 投手 | .645 → .251 | 4 → 20 | 5 → 19 |

Gの下位群で、いずれかの軸に15点以上の余地があるのは野手87/96、投手89/96。下位群の普通型は野手83/96、投手82/96で、低初期能力を晩成型だけで説明できない。余地の存在は、同じ速度で伸びることや在籍を保証しない。[生成結果](audits/growth-p0/recruits.json)

## 戦力外と育成の境界

標準の戦力外判定は現在の基礎能力、観測された成長、役割別の一軍稼働・WAR、二軍実績と入団後の経過年数を用いる。22歳・平均能力30・出場実績なしの同じ投手の内部ピークと潜在能力を変えても、各シーズンの判定確率は一致した。潜在能力そのものは保護されない。個別の戦力外が若手保護の不足によるものかは自然キャリアで切り分ける。

重点軸の余地0の境界では22歳・34歳とも練習が実施扱いにならず、34歳では維持ポイントも入らなかった。余地10との対照で分岐を確認した。適応型の軸切り替えと、成熟後の維持を直接成長の停止条件から分ける案は別々に検証する。[境界試験](audits/growth-p0/boundaries.json)

## 再現

```bash
mkdir -p /tmp/dbe-p0
python -c 'import json,pathlib; root=pathlib.Path("/tmp/dbe-p0"); [(root/name).write_text(source) for name,source in json.load(open("engine_bundle.json")).items()]'
PYTHONPATH=/tmp/dbe-p0:tests python tests/growth_p0_audit.py --cohort-only --output /tmp/recruits.json
PYTHONPATH=/tmp/dbe-p0:tests python tests/growth_p0_audit.py --boundaries --output /tmp/boundaries.json
PYTHONPATH=/tmp/dbe-p0:tests python tests/growth_p0_audit.py --workers 2 --years 3 --output /tmp/careers.json
```

G/Hの比較は既存の同一4,000初期選手による制御比較を参照。3年間の重点軸増分はG +12.06、H +13.21。Hの標準世界での起用・戦力外・インフレへの影響は未検証のため暫定候補に追加しない。[前回のG/H再実行](audits/career-depth/research-g-h.json)
