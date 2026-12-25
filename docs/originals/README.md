# Original-language documents

This folder keeps byte-for-byte copies of the documents that contained Chinese text,
as they stood before the English translation of 2026-12-24 (commit `2666706`). Paths
mirror the repository root; only `AGENTS.md` is renamed, so that tools do not load the
old copy as live instructions.

| Original | English version |
| --- | --- |
| [AGENTS.original.md](AGENTS.original.md) | [AGENTS.md](../../AGENTS.md) |
| [docs/11_axioms.md](docs/11_axioms.md) | [docs/11_axioms.md](../11_axioms.md) |
| [docs/13_daqiush_2over1.md](docs/13_daqiush_2over1.md) | [docs/13_daqiush_2over1.md](../13_daqiush_2over1.md) |
| [docs/14_bidding_terminology.md](docs/14_bidding_terminology.md) | [docs/14_bidding_terminology.md](../14_bidding_terminology.md) |
| [docs/15_daqiush_slam.md](docs/15_daqiush_slam.md) | [docs/15_daqiush_slam.md](../15_daqiush_slam.md) |
| [docs/18_block_scout.md](docs/18_block_scout.md) | [docs/18_block_scout.md](../18_block_scout.md) |
| [docs/reviews/daqiush-1nt-seed41.json](docs/reviews/daqiush-1nt-seed41.json) | [docs/reviews/daqiush-1nt-seed41.json](../reviews/daqiush-1nt-seed41.json) |

The English versions are the maintained documents. These copies are not updated, are
not current agent instructions, and may contain relative links that only work from
their original locations. When a translation and the owner's original wording seem to
differ, the original wording decides.

To restore one, copy it back from the repository root, for example:

```sh
cp docs/originals/docs/11_axioms.md docs/11_axioms.md
```
