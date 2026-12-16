---
title: Plumbline
description: A local workbench for testing HTTP APIs
hide:
  - navigation
---

# Plumbline

Plumbline is a workbench for testing HTTP APIs, similar to Postman. You write a request, send it, and look at the response. You can save requests, reuse values between them, and check that an API still answers the way it should.

It runs on your own computer. There is no account and no cloud, and everything you save stays with you.

![The Plumbline window with a saved request on the left and its response on the right](assets/images/workbench.png)

[Install Plumbline](guide/install.md){ .md-button .md-button--primary }
[Send your first request](guide/first-request.md){ .md-button }

## What you can do

- **Send any HTTP request**, with JSON, forms, files or GraphQL, and [see the response](guide/responses.md) as a tree, as text or as a preview.
- **Import a whole API** [from its OpenAPI document](guide/openapi.md), or bring your [Postman collections and cURL commands](guide/import-export.md).
- **Switch between servers** with [environments and variables](guide/variables.md), without editing your requests.
- **Check the answers** with [simple rules](guide/checks.md) or [your own test code](guide/tests.md), and [run a whole collection](guide/runner.md) at once.
- **Share your work** by [exporting it](guide/import-export.md), or through [a file in your repository](guide/shared-files.md).

## What it does not do

Plumbline has no OAuth 2 sign-in flow, WebSocket, gRPC or mock servers, and it does not sync between computers. It does not run Postman's pre-request and test scripts.

## Free and open source

Plumbline has the [MIT license](https://github.com/MarkoSterk/plumbline/blob/main/LICENSE): you can use, change and share it freely. To run it from source or work on the code, see the [developer documentation](developers/index.md).
