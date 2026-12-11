# LS-UAI DEV.10 owner acceptance

Source: [Issue #53, owner instruction](https://github.com/ahay20004/LASERSTONE/issues/53#issuecomment-7622966633). The isolated baseline is `f5d02aa`.

## Implemented local workflow

The Council dialogue reuses the existing `optical_fixture` operation. In the message form, select **Request synthetic check from chat**. The message is recorded as task context. The engine receives the fixed synthetic fixture. Approve the task, run it and check that the activity log shows `LOCAL_RUN_STARTED`, `LOCAL_RUN_EVIDENCE` and `AGENT_REPLY` with the same task ID. The response links to a SHA-256 digest of the computed result. A queued or approved task can be cancelled before execution. The fixed calculation runs to completion once started. The receipt identifies local computation and carries no independent scientific validation.

On desktop, unlock owner dialogue to select an existing managed research project. Its dialogue is keyed by the managed project ID in the existing local SQLite dialogue store. Current controls for legacy local workspaces are unchanged. The owner can explicitly opt into a read of the fixed Issue #53 with the existing authenticated GitHub CLI. The request transmits the fixed issue endpoint through the CLI and records only verified issue state, timestamp and link or an unavailable status. Project information and chat text are excluded from the request. No GitHub write action is supported.

## Cross-device owner acceptance

Use the existing owner-controlled environment for `LASERSTONE_RESEARCH_OWNER_TOKEN`, `LASERSTONE_TAILNET_HOST` and `LASERSTONE_TAILNET_OWNER`. On the Windows workstation launch the current checkout with `python -m research_studio_v8.app --synthetic-only --uai-acceptance`. Use the configured private Tailscale Serve HTTPS route to loopback port 8787, with the owner login header and no public Funnel. Use the actual Android browser signed in to the approved tailnet owner account. Enter the owner token locally. Use fictional task inputs on both devices.

Check the platform revision, submit and approve the synthetic optics task on Windows, and verify the same task and evidence digest on Android. Check rejection of anonymous and unauthorized access, restart the Windows process, reauthenticate and verify the same task, status and digest on both devices. A narrow desktop viewport and locally generated proxy headers only verify the UI and server contract. Record the actual Android browser and device separately when available.

## Provider activation

The OpenAI Responses API, Codex SDK and app-server adapters retain their approval gates. The existing Ollama smoke test is loopback-only and accepts a fixed synthetic prompt. The application reports external providers offline and streaming unavailable until an approved live provider is connected. Owner approval needs the selected provider/model, eligible account or API project, budget and enforceable limits, verified retention controls, approved synthetic disclosure, and tool/file permissions where applicable. Use existing server-side credential storage.
