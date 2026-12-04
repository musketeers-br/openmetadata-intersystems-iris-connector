# patches-upstream

Reviewed copies of files in `patches/`, rebased on OpenMetadata `main`, for `make om-branch` (spec 009).

`patches/` stays the diff against the pinned version (`openmetadata.version`), which `make om-import` and
`make om-export` use. When a patch no longer applies to `main` and a three-way merge cannot place it, a copy with the
same file name goes here; `make om-branch` uses it instead of the pinned one and says so in its report.

- `openmetadata-ui__src__main__resources__ui__src__utils__DatabaseServicePureUtils.ts.patch`: on `main` the Informix
  loader sits where the pinned patch adds IRIS; the copy keeps the alphabetical order (Informix, IRIS, MariaDB).

A copy is deleted when the pin moves past the base it was rebased on: once `openmetadata.version` names a release that
has the upstream change (here the Informix loader), `make om-export` writes the patch in `patches/` against it, and
the copy would only hide that newer patch, since `make om-branch` takes a copy whenever one exists. Delete it in the
same commit that moves the pin, and also as soon as the pinned patch applies to `main` again.
