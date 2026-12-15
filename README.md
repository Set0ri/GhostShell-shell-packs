# Shelldex

Shelldex is the optional companion catalog for [GhostShell](https://github.com/Set0ri/GhostShell-OSS). Choose from 46 packs in the app. The 13 built-in shells work offline.

## Install a pack

Open the desktop store and choose a shell. GhostShell downloads the matching ZIP, verifies its size and SHA-256 digest, checks its manifest and installs it under `packs/installed/`. You need Python 3 to unpack downloads.

For offline use, put the ZIP in `Shelldex/zips/` next to your GhostShell repository and use the same install control. Use matching versions of the [catalog](registry.json) and app. A checksum mismatch means that the versions disagree or the file is incomplete.

## Browse the files

- [registry.json](registry.json) lists the active packs, download sizes and checksums.
- [zips](zips/) contains one installable archive per shell.
- [packs](packs/) contains the expanded source files.
- [Archived catalog](archive/registry.json) preserves the previous records for Carmine Sweetheart, Key Wanderer and Spotlight Dancer. Their ZIPs remain available for existing installations.

## Contribute

Use a unique lowercase slug and include the creator, source and applicable permissions in the manifest. Include idle, walk and run previews. Update both registry copies in GhostShell when changing an archive. Check the individual artwork terms before redistributing a pack.
