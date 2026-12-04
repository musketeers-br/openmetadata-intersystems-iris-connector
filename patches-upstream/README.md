# patches-upstream

Reviewed copies of files in `patches/`, rebased on OpenMetadata `main`, for `make om-branch` (spec 009).

`patches/` stays the diff against the pinned version (`openmetadata.version`), which `make om-import` and
`make om-export` use. When a patch no longer applies to `main` and a three-way merge cannot place it, a copy with the
same file name goes here; `make om-branch` uses it instead of the pinned one and says so in its report.

- `openmetadata-ui__src__main__resources__ui__src__utils__DatabaseServicePureUtils.ts.patch`: on `main` the Informix
  loader sits where the pinned patch adds IRIS; the copy keeps the alphabetical order (Informix, IRIS, MariaDB).

When a copy is no longer needed (the pinned patch applies to `main` again), delete it.
