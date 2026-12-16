# Troubleshooting

## "Could not connect to … Is the server running?"

Nothing answered at that address. Check the line under the URL: it shows the address after the variables are filled in. Is the port right, is the server started, and is the right environment selected?

If you need a proxy to reach the server, turn on the [system proxy](settings.md#the-settings).

## "Could not set up a secure connection"

The certificate of the server is not valid or not known to Plumbline, which is common for test servers. If you trust the server, turn off **Verify TLS certificates** on the *Options* tab of the request.

## "No response within … seconds"

The server took longer than the time limit of the request. Raise it on the *Options* tab.

## "No value for …" or "Sent without a value for …"

A [variable](variables.md) has no value. Select an environment that has it, or add it to the collection or the globals. Check the spelling too: upper and lower case matter.

## "No environment is selected to store it in"

A request [captures](checks.md#capture-values) a value into the environment, but the list at the top right says *None*. Select an environment, or store the value in the collection or the globals.

## "Attach the file … again"

The request came from an import. Files are not in exports, so choose the file again on the *Body* tab.

## Tests fail with "Python tests need Plumbline to run from its folder"

The installed program cannot run Python tests. Write them in [JavaScript](tests.md#write-a-test), or run Plumbline [from source](../developers/index.md).

## An imported API has no address

The OpenAPI document does not say where the API runs. Enter the address, for example `http://localhost:3000`, as `base_url` in an [environment](openapi.md#variables).

## Plumbline does not start

A message says why. If your data was used by a newer version, see [Use an older version](install.md#use-an-older-version). For anything else, look at the newest lines in `%APPDATA%\Plumbline\logs`.

## Something else

Look for an existing report, or [write a new one](https://github.com/MarkoSterk/plumbline/issues). Say what you did, what happened and what you expected. The folder `%APPDATA%\Plumbline\logs` may have more details. Remove tokens and passwords before you post anything.
