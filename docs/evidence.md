# Verified lab evidence

Historical results from December 9–10, 2026, in the private learning lab, prior to the public snapshot.

| Build | Observed outcome |
|---|---|
| CD #13 | Target CD #8 rejected because its result was FAILURE; no production mutation |
| CD #14 | Restored v1.0.5 from CD #7 / CI #17; requester recorded; both database records preserved |
| CI #21 / CD #15 | Automated deployment of v1.0.7 after manual rollback; previous successful CD #14 matched actual runtime |
| CI #22 / CD #16 | v1.0.8 passed CI but returned HTTP 503 in production; 20 health attempts failed |
| CD #16 recovery | Restored v1.0.7 (CI #21); health, version and database read verified; original CD FAILURE |
| CI #23 / CD #17 | Reverted experimental source, six tests passed, image published by verified digest, runtime verified |

## Recovery report excerpt (abridged)

```json
{"status":"SUCCESS","phase":"VERIFIED","cd_build_number":16,"attempted_release":{"version":"1.0.8","build_number":22},"previous_release":{"version":"1.0.7","ci_build_number":"21"}}
```

This is an abridged transcription of the actual lab report, not a complete raw artifact. The candidate was started at 14:08:45 (console time), automatic recovery began at 14:09:55, and restored runtime verification passed at 14:09:59. This measures logged events, not measured user-facing downtime.

The final lab release used source commit `7157aaac9e01bbab36e1aec98b6ebea4fcdaddfc` and image digest `sha256:2c9776707c8057d52ab0a403cb22244c037ee37a21194c16a962355d4db1cc68`. These refer to the private lab, not the new public repository's initial commit.

## Remaining work

Registry fallback during rollback has not been separately exercised. Manual failure after mutation and artifact-storage failure are designed but not independently injected. No claim of high availability, zero downtime, complete security audit, or database disaster recovery is made.
