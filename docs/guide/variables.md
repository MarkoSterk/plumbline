# Variables and environments

A variable is a name for a value that you use in several places or that changes, such as the address of the server or a token. Write it as `{{name}}`:

```text
{{base_url}}/api/orders/{{order_id}}
```

Variables work in the URL, the query, headers, credentials and the body, and in the expected values of checks. The value of a variable can use other variables.

## Environments

An environment is a set of variables. Create one for each server you work with, for example *Local* and *Staging*, with the same names and different values. Then you switch the server with one click.

![An environment with its variables](../assets/images/environment.png)

1. Open **Environments** in the sidebar and choose **+**.
2. Enter a name, then the variables and their values.
3. Choose **Save**.
4. Select the environment in the list at the top right of the window.

## Where a value comes from

You can define variables in three places. When the same name is in more than one, the first in this list wins:

1. The **environment** that is selected
2. The **collection** the request is in, under *Credentials, variables, name*
3. The **globals**, which every request in the workspace can use. They are at the top of the list of environments.

This lets you put a default value into the collection and override it in one environment.

The line under the URL shows the result before you send. If a variable has no value anywhere, Plumbline says so there, and sends the text `{{name}}` as it is.

## Secret variables

Tick **Secret** for tokens and passwords. The value is then hidden on the screen, and left out when you [export](import-export.md) or [share](shared-files.md) your work.

It is still stored unencrypted on your computer, see [Data and safety](data-and-safety.md).

## Generated values

These names give a new value every time they are used:

| Name | Value |
| --- | --- |
| `{{$uuid}}` | A random UUID. `{{$guid}}` and `{{$randomUUID}}` do the same. |
| `{{$timestamp}}` | The current time in seconds since 1970 |
| `{{$isoTimestamp}}` | The current time, such as `2026-01-31T09:30:00.000Z` |
| `{{$randomInt}}` | A whole number from 0 to 1000 |

## Set variables from a response

A request can store a part of its response in a variable, for example the id of an order it created. See [Capture values](checks.md#capture-values).
