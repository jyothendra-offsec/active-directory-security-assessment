# Active Directory Security Assessment Lab

Build a small, isolated Windows domain, test four common identity attacks against it, and check what the logs show before and after each fix.

The repository contains the PowerShell build scripts, a tested firewall policy, attack and detection runbooks, and evidence templates. A fifth attack, Golden Ticket, is covered as a written plan.

> [!IMPORTANT]
> **The Windows lab has not been deployed yet.** The firewall policy and script syntax are tested on Linux. Every attack exercise is marked `NOT RUN` in the [ledger](templates/execution-ledger.csv), and no attack result is claimed.

> [!WARNING]
> Use only disposable VMs you own, on isolated networks. The scripts change IP settings, create a forest and reboot. The router policy replaces all existing firewall rules. Read [Security and scope](SECURITY.md) first.

## The lab

![Lab layout: DC01, SRV01 and the client network each connect to FW01. Clients and SRV01 can reach domain services on DC01. Client access to SRV01 is blocked.](assets/architecture.png)

| VM | Address | RAM / CPU | Role |
|---|---|---|---|
| DC01 | 10.77.10.10 | 4 GB / 2 | Windows Server 2022, domain controller and DNS |
| SRV01 | 10.77.20.20 | 4 GB / 2 | Windows Server 2022, domain member |
| WS01 | 10.77.30.30 | 4–6 GB / 2 | Windows 11 Pro or Enterprise, domain client |
| AUDIT01 | 10.77.30.50 | 4 GB / 2 | Linux assessment workstation |
| FW01 | .1 in each subnet | 1 GB / 1 | Debian router with nftables |

The domain is `corp.lab.test`. Each subnet is a /24 on its own VirtualBox internal network, with no internet access. WS01 and AUDIT01 share a subnet, so FW01 cannot filter traffic between them.

**You need** a host with hardware virtualization, 32 GB RAM, about 200 GB of free disk, and your own Windows installation media and licenses or evaluation copies.

## Exercises

| Exercise | ATT&CK | Main evidence |
|---|---|---|
| Kerberoasting | T1558.003 | DC01 event 4769 |
| Password spraying, one attempt on each of two accounts | T1110.003 | Events 4771, 4776 and 4625 |
| Pass-the-Hash | T1550.002 | SRV01 events 4624 and 5140 |
| Lateral movement through local admin rights | T1021.002 | SRV01 logon and share events, FW01 counters |
| Golden Ticket, written plan only | T1558.001 | Events 4768 and 4769 matched with target activity |

BloodHound and PowerView map the directory first. The baseline has no planted route to Domain Admin; you add one weakness at a time and remove it afterward.

![Exercise cycle: form a hypothesis, validate one path, collect evidence, remediate, repeat the test, report the result.](assets/evidence-workflow.png)

## Build and run it

1. Create the VMs and networks, then configure FW01: [LAB-SETUP, sections 1–2](docs/LAB-SETUP.md).
2. Run the scripts in the order given in [LAB-SETUP, section 3](docs/LAB-SETUP.md#3-configure-windows):

   | Script | Run on | Purpose |
   |---|---|---|
   | `00-Network.ps1` | DC01, SRV01, WS01 | Static address, DNS and hostname |
   | `01-NewForest.ps1` | DC01 | Create the forest |
   | `02-SeedDirectory.ps1` | DC01 | Add OUs, groups, users and a service account |
   | `04-LoggingGPO.ps1` | DC01 | Turn on PowerShell script block logging |
   | `03-JoinDomain.ps1` | SRV01, WS01 | Join the domain |
   | `05-AuditPolicy.ps1` | All three | Turn on the audit events the exercises need |
   | `06-HealthCheck.ps1` | All three | Show DNS, time, domain and firewall state |
   | `08-TestSegmentation.ps1` | WS01 | Compare reachable ports with the policy |

3. Power off all VMs and take one coordinated snapshot.
4. Work through the [assessment runbook](docs/ASSESSMENT.md). Export logs with `07-CollectEvidence.ps1` and read them with the [detection guide](docs/DETECTION.md).
5. Fix the weakness, repeat the same test, and record both results in the [ledger](templates/execution-ledger.csv) and a [finding](templates/FINDING.md).

## Tests you can run now

These need no Windows VMs. The images show the saved output of real runs.

**Firewall policy.** Loads [`router.nft`](config/router.nft) in temporary Linux network namespaces and sends packets through it. Your own firewall is not changed. Needs root, `iproute2` and `nftables`.

```bash
sudo python3 tests/test_router_policy.py
```

![Terminal output of the router policy test. All checks pass: the tested domain ports on DC01 (TCP 53, 88, 389 and 445) are open, access to SRV01 is blocked, and 200 of 200 dropped packets are counted.](assets/router-policy-test.png)

**Repository and script syntax.** The second command needs [PowerShell 7](https://github.com/PowerShell/PowerShell); it parses the scripts without running them.

```bash
python3 tests/validate_static.py
```

```bash
pwsh tests/check_powershell.ps1
```

![Terminal output of the static checks. Topology, links, CSV files, ledger and all nine PowerShell scripts pass.](assets/static-checks.png)

[What has been tested](docs/VALIDATION.md) lists what these checks do not cover.

## Reading results

- A BloodHound edge is a lead until you confirm its prerequisites.
- A requested service ticket does not mean the password was recovered.
- A successful logon does not mean admin rights.
- A failed connection does not prove the firewall blocked it. Check the FW01 counters and that the target was listening.

Keep tickets, hashes, event logs and BloodHound exports out of Git. Commit only reviewed, redacted findings.

## Documentation

| Document | Contents |
|---|---|
| [LAB-SETUP](docs/LAB-SETUP.md) | VMs, router, Windows build, optional weaknesses, troubleshooting |
| [ASSESSMENT](docs/ASSESSMENT.md) | Prerequisites, procedure, evidence and fixes for each exercise |
| [DETECTION](docs/DETECTION.md) | Event IDs, what they show and where they mislead |
| [MAPPINGS](docs/MAPPINGS.md) | ATT&CK techniques and NIST SP 800-53 controls |
| [INTERVIEW-GUIDE](docs/INTERVIEW-GUIDE.md) | Design decisions, limitations and common questions |
| [VALIDATION](docs/VALIDATION.md) | What has and has not been tested |
| [REFERENCES](docs/REFERENCES.md) | Vendor, ATT&CK and NIST sources |

## License

Original material belongs to 0xjyothendra. Modifying or redistributing it requires written permission. Third-party content and earlier licensed releases keep their own terms. See [LICENSE](LICENSE).
