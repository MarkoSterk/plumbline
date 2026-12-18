# Release notes

What changed in each version of Plumbline, newest first. To update, or to go back to an older version, see [Install Plumbline](guide/install.md#update).

## 0.3.1 <small>18 December 2026</small> { #0.3.1 }

### Fixed

- On macOS, Plumbline started new copies of itself without end. It now starts once.

## 0.3.0 <small>18 December 2026</small> { #0.3.0 }

### New

- [OpenAPI documents](guide/openapi.md) in YAML can be imported too, by their URL, as a file or pasted.
- The [response tree](guide/responses.md#work-with-the-tree) has one **Expand All** or **Collapse All** button, next to **Copy**, in place of the **⊞** and **⊟** buttons. New responses open expanded or collapsed, the way you last left it.
- Plumbline runs on [macOS and Linux](guide/install.md) too. Each release has a disk image for Macs with Apple or Intel processors, and an archive for 64-bit Linux, next to the Windows installer.

## 0.2.1 <small>17 December 2026</small> { #0.2.1 }

### Fixed

- In the installed program, [exports](guide/import-export.md) and **Save** on a [response](guide/responses.md) did nothing. They now store the file.

## 0.2.0 <small>16 December 2026</small> { #0.2.0 }

The first release, with an [installer for Windows](guide/install.md). If you ran version 0.1.0 from its source code, this is what changed since then.

### New

- Plumbline is a Windows program with its own window and icon. An update keeps your data, and makes a copy of it first when the way it is stored changes.
- You can [install an older version](guide/install.md#use-an-older-version) over a newer one.
- [Import an API from its OpenAPI document](guide/openapi.md): each group of the API becomes a collection of ready requests.
- [Test a response with your own code](guide/tests.md), in JavaScript or Python.
- [Share a workspace through a file](guide/shared-files.md), for example in a repository. Plumbline reads it again at every start.
- [JSON and XML responses open as a tree](guide/responses.md#work-with-the-tree) that you can search, fold and copy from.

### Fixed

- Requests to `localhost` no longer wait for an IPv6 address on Windows.
- cURL commands copied for the Windows command prompt are read correctly. The value of an option that Plumbline does not know is no longer taken for the URL.
- A `+` that you type in a query is sent as it is. A `+` in a variable or an API key is encoded, so that it arrives as a `+`.
- [Captured values](guide/checks.md#capture-values) are all kept when several requests run at the same time.
- [Checks](guide/checks.md) compare numbers exactly.
