# What has been tested

The Windows lab has not been deployed. Nothing here is evidence of a successful attack, a detection rate or a remediation result.

## Tested on Linux

| Check | Command | What it covers |
|---|---|---|
| Router policy | `sudo python3 tests/test_router_policy.py` | Loads `config/router.nft` in network namespaces and sends real packets between stand-ins for the four lab hosts |
| Repository | `python3 tests/validate_static.py` | Topology addresses, local links, CSV columns, ledger entries |
| PowerShell | `pwsh tests/check_powershell.ps1` | PowerShell's own parser, plus PSScriptAnalyzer when installed; `PSAvoidUsingWriteHost` is excluded |

Recorded output: [router policy](../tests/router-policy-output.txt), [repository and PowerShell](../tests/validation-output.txt). Recorded on 2026-12-23 with nftables 1.0.9, PowerShell 7.4.6 and PSScriptAnalyzer 1.23.0.

The router test first confirms that every listener answers without a firewall, so a blocked result comes from the policy. Its endpoints are plain sockets, not Windows services, and it covers selected TCP ports, not every allowed port.

The PowerShell check does not run the scripts. It cannot show that the Windows cmdlets behave as intended, and the lab uses Windows PowerShell 5.1, not PowerShell 7.

## Still to test in the lab

1. Run the build order in [LAB-SETUP](LAB-SETUP.md) on disposable VMs with Windows PowerShell 5.1.
2. Verify DNS, time, domain join, GPO application, effective auditing and the router policy with real Windows hosts.
3. Run each authorized exercise and keep the evidence. Golden Ticket is an optional manual plan with no automation here.
4. Update the [ledger](../templates/execution-ledger.csv). Publish findings only after reviewing and redacting them.
