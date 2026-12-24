# Security and scope

## Where this may run

Run it only on disposable VMs you control, inside the `10.77.0.0/16` lab. Never connect the lab to an employer, university, VPN or production identity system.

Before each exercise, write down the scope, exact hosts, allowed techniques and stop conditions in a private note. Record source, target, identity and start/end times in the [execution ledger](templates/execution-ledger.csv).

## Running it safely

- Install updates and tools first, then remove temporary internet adapters. Check that no route leads to an external gateway.
- Use the VM console for any change that may interrupt networking.
- Leave endpoint protection on. If it blocks a technique, record that as the result.
- Stop on unexpected external traffic, non-lab identities, lockouts, instability or missing logs.
- To reset, power everything off and restore the coordinated snapshot of all VMs. Do not roll back DC01 alone while the others run. This advice fits only this disposable single-DC forest.

## Secrets

Do not use real passwords. Keep test secrets in a local password manager, never in GitHub issues or commits. `.gitignore` blocks common ticket, hash and log files, but it is a backstop: read `git status` before every commit.

## Reporting a problem

To report a flaw in the scripts or firewall policy, or a leaked secret, use **Security > Report a vulnerability** on GitHub if the button is shown. If it is not, open an issue that asks for a private contact and leave out the details.

The optional weaknesses in [LAB-SETUP section 5](docs/LAB-SETUP.md#5-optional-exercise-conditions) are intentional.
