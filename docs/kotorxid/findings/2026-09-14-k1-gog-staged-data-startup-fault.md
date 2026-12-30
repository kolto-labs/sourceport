# K1 GOG staged startup: incomplete data tree fault and repair receipt

**Evidence class:** static staged-install diagnosis plus one live menu-boot
validation. The raw GOG executable/proxy were held unchanged across the repair.
This is not a gameplay, route-completion, or executable-parity receipt.

## Fault observation

The run5 staged K1 startup repeatedly faulted before a responsive menu. In
`/dev/shm/kpharness-k1-run5/kotorphasor.log`, lines 206--207 record an access
violation at `pc=0x0040D69F`, reading address `0x00000B48` (`at=0xb48`), after
the harness had installed 19 hooks for `k1_gog_103`. The raw GOG image was the
recorded executable source; this finding does not attribute the fault to the
executable or the proxy.

## Static diagnosis and repair

The staged `K1_auto` `chitin.key` (SHA-256 prefix `2029ec...`) had no matching
`data/*.bif` files. Static comparison found the complete Steam tree at
`<local-workspace>/MyBook/SteamLibrary/steamapps/common/swkotor/data`:
its BIF files match that key byte-for-byte, with 26 of 26 expected BIFs and
25,836 KEY references reported. Replacing the incomplete staged data tree with
that complete, matching Steam data tree repaired the staging defect.

This establishes a data/key inconsistency in the failed staging and a bounded
repair for it. It does not identify the specific game dereference or prove
that no other startup fault can occur.

## Live validation boundary

Run6 used the same raw GOG executable and proxy with the repaired data staging.
It reached a responsive menu with 19 installed hooks and no recorded fault.
The run6 session log records a live harness channel for `k1_gog_103` with 19
hooks. That is a menu-startup validation only; it does not prove save loading,
gameplay, an Endar route, or any completion condition.
