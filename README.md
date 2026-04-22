# grocery-price-archive

Daily raw-artifact snapshots of Canadian grocery price data sources,
committed to git by a scheduled GitHub Action. This repo is the
pipeline's **disaster-recovery fallback** and historical audit trail.

Each JSON file under `sources/<source_name>/<YYYY-MM>/` is a raw API
response captured at a specific time. Filenames embed the capture date
and a content-hash suffix so responses that didn't change don't get
re-written — `git log` on a file is a free price timeline.

## Scope

- **What's here**: raw API responses, not parsed observations. If the
  main pipeline's Supabase DB is ever lost, the pipeline can be replayed
  from this archive without re-hitting the sources.
- **What's not here**: no business logic, no normalization, no secrets,
  no Supabase credentials. This repo stays public and independent.
- **Sources**: currently only `statcan_wds` (Statistics Canada Web Data
  Service, table 18-10-0245-01 for Ontario). Others land as the main
  pipeline adds them.

## How it runs

- A single GitHub Actions workflow (`.github/workflows/snapshot.yml`)
  runs daily at 10:00 UTC (06:00 Eastern) and on manual dispatch.
- It runs the snapshot script for each source in a matrix, writes any
  new or changed artifacts, and commits if the working tree changed.

## License

Data here is redistributed from public government sources under the
terms those sources publish it (Statistics Canada Open Licence for
`statcan_wds`). The small amount of code in `src/` is released under
[CC0 1.0](./LICENSE.md) — public domain, use it however.

## Related

The main pipeline repo (`grocery-price-pipeline`) is where the parser,
normalization, Supabase schema, and retrieval-facing columns live. This
repo is intentionally decoupled from it.
