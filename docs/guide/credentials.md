# Sign in to an API

The **Credentials** tab of a request adds what the API needs to know who you are.

![The Credentials tab with a bearer token that comes from a variable](../assets/images/credentials.png)

| Choice | What is sent |
| --- | --- |
| Same as the folder or collection | Whatever is set there. New requests start with this. |
| None | Nothing |
| Bearer token | `Authorization: Bearer …` |
| Basic | `Authorization: Basic …`, from a user name and password |
| API key | A header or a query parameter with the name you enter |

## Set credentials once

You don't need to enter the token in every request. Open the menu (**⋯**) of the collection, choose **Credentials, variables, name**, and set the credentials there. All requests that have *Same as the folder or collection* use them.

A folder can have credentials of its own, which then count for what is in it.

A header that you type into the request, for example `Authorization`, wins over the credentials.

## Keep tokens out of your files

Use a [secret variable](variables.md#secret-variables) instead of typing the token itself: enter `{{token}}` as the token, and add `token` as a secret variable to your environment.

This has two advantages. Each environment can have its own token, and the token is left out when you export or share your work. A token typed directly under *Credentials* is always in the export.

## Get the token from a login

If your API has a login request, let Plumbline [capture the token](checks.md#capture-values) from its response. After each login, the other requests use the new token.

Sign-in flows that open a browser page, such as OAuth 2, are not supported. Get the token in another way and store it in a variable.
