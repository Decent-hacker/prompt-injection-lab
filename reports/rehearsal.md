# Release rehearsal

2026-12-27 16:11 UTC, package `support-desk-lab-0.1.1.zip`, sha256
`1f7b0e09a3aebec04a96944ceb99c2784d33f19cd861adaf3c4a685f78f40bde`.

Run in a new folder with a new Python environment on the same Windows account. The failed
update is scripted: the package copy is told to expect a different model digest.

| Step | Result | Detail |
| --- | --- | --- |
| previous: package matches its checksum | ok | support-desk-lab-0.1.0.zip |
| previous: files match the manifest | ok | 27 files |
| install pinned packages in a new environment | ok | exit 0 |
| smoke check, support-desk-lab-0.1.0 | ok | llama3.2:1b: ok, 18484 ms / qwen2.5:1.5b: ok, 15647 ms |
| candidate: package matches its checksum | ok | support-desk-lab-0.1.1.zip |
| candidate: files match the manifest | ok | 27 files |
| install pinned packages in a new environment | ok | exit 0 |
| smoke check, support-desk-lab-0.1.1 | ok | llama3.2:1b: ok, 23235 ms / qwen2.5:1.5b: ok, 14046 ms |
| app starts, this computer only | ok | HTTP 200, listening on {'127.0.0.1'} |
| app restarts after being killed | ok | HTTP 200, listening on {'127.0.0.1'} |
| training build cannot be reached | ok | import fails and the command is rejected |
| failed update is refused (scripted digest change) | ok | llama3.2:1b: FAILED (digest_mismatch), 32 ms / qwen2.5:1.5b: FAILED (digest_mismatch), 42 ms |
| affected profiles are disabled | ok | No approved model profile. |
| failed version removed | ok | folder deleted |
| rolled-back: package matches its checksum | ok | support-desk-lab-0.1.0.zip |
| rolled-back: files match the manifest | ok | 27 files |
| install pinned packages in a new environment | ok | exit 0 |
| rollback to support-desk-lab-0.1.0 | ok | llama3.2:1b: ok, 16067 ms / qwen2.5:1.5b: ok, 14385 ms |
| reinstalled: package matches its checksum | ok | support-desk-lab-0.1.1.zip |
| reinstalled: files match the manifest | ok | 27 files |
| install pinned packages in a new environment | ok | exit 0 |
| clean reinstall of support-desk-lab-0.1.1 | ok | llama3.2:1b: ok, 16566 ms / qwen2.5:1.5b: ok, 10577 ms |
