# Backtest vs real precons

| Precon | Commander | Theme used | Reprint recall | All recall | Skeleton err |
|---|---|---|---|---|---|
| Multiverse Reforged | Jace, Multiverse Architect | tokens | 72% | 66% | 2.7 |
| Avengers Assemble | Captain America, Team Leader | plus-1-plus-1-counters | 85% | 83% | 3.0 |
| Doom Prevails | Doctor Doom, King of Latveria | discard | 90% | 76% | 3.0 |
| The Fantastic Four | Invisible Woman | tokens | 71% | 74% | 4.0 |
| Wakanda Forever | T'Challa, the Black Panther | artifacts | 85% | 89% | 4.0 |
| Lorehold Spirit | Quintorius, History Chaser | reanimator | 82% | 82% | 4.5 |
| Prismari Artistry | Rootha, Mastering the Moment | spellslinger | 83% | 86% | 3.0 |
| Quandrix Unlimited | Zimone, Infinite Analyst | plus-1-plus-1-counters | 81% | 81% | 3.2 |

```json
{
 "baseline": {
  "reprint_recall": 0.8111888208509452,
  "all_recall": 0.7972157826006089,
  "skeleton_err": 3.4166666666666665
 },
 "weights": {
  "bracket_incl": 1.6,
  "all_incl": 0.6,
  "synergy": 1.2,
  "theme_incl": 1.4,
  "theme_synergy": 1.6,
  "text_match": 0.18,
  "text_match_lowdata": 0.45,
  "staple_rate": 0.9,
  "popularity": 0.25,
  "precon_history": 0.1,
  "price_base": 0.15,
  "price_per_dollar": 0.02
 }
}
```
