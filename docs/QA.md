# QA results | Wisecow

Evidence from the WSL2 lab and GitHub Actions run logs, December 2026. The local environment used Ubuntu 22.04, Docker 29.1.3 and a single kind node running Kubernetes v1.37.0.

| Check | Observed result |
| --- | --- |
| Native Bash baseline | HTTP 200 with a fortune and cow |
| Docker 1.0 | Initial HTTP request timed out after 10 seconds. Fortune reported no database. |
| Docker 1.1 | Added fortunes-min. Quote generation and HTTP 200 passed on retest. The original timeout cause remains unconfirmed. |
| Pod privileges | UID 999, effective capabilities zero, NoNewPrivs 1 |
| Kubernetes HTTP | 10 of 10 sequential port-forwarded requests returned 200 |
| Recovery | Deleting the pod triggered replacement. A subsequent request through the Service returned HTTP 200 and a cow. |
| TLS | OpenSSL verified wisecow.local and curl verified 127.0.0.1 using the supplied certificate. TLS 1.3 negotiated TLS_AES_256_GCM_SHA384. |
| HTTPS | 10 of 10 sequential requests returned 200. Mean 40.70 ms, range 32.55–53.54 ms. A separate request verified content. |

## CI evidence

- [8e7e157](https://github.com/hackall3450/accuknox-qa-assessment/actions/runs/52096338947) passed the Docker smoke test on attempt one. Both registry tags returned the same digest.
- [4f8d239](https://github.com/hackall3450/accuknox-qa-assessment/actions/runs/52097017396) passed deployment and Service verification in kind.
- [08b133a](https://github.com/hackall3450/accuknox-qa-assessment/actions/runs/52098380282) passed HTTPS verification and cleanup in a 2m39s job. The job reported a Node 20 deprecation warning for the checkout and registry login actions.

## Interpretation

The local samples measure sequential requests through port forwarding. They do not measure concurrent load, production availability or uninterrupted failover. Nginx readiness checks its own health endpoint. The separate HTTPS content test checks the backend. Minimal HTTP headers and sequential processing remain limitations of the original server.

## Monitoring regression checks

Run python3 -B -m unittest discover -s tests -v from the repository root. The suite uses loopback servers and temporary certificates. It covers repeated HTTP 200 responses, redirects, 404, 503, incorrect content, timeout, trusted and untrusted TLS, invalid inputs and a forced process-count alert. These tests are independent of the earlier deployment runs.
