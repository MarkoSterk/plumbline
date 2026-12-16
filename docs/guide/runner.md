# Run a collection

A run sends all saved requests of a collection or folder one after another. With [checks](checks.md) or [tests](tests.md) in the requests, this tells you in a few seconds whether an API still works.

1. Select the [environment](variables.md#environments) you want to test.
2. Open the menu (**⋯**) of the collection or folder and choose **Run**.
3. Untick the requests you want to leave out.
4. Choose **Run**.

![The result of a run with three requests](../assets/images/runner.png)

A run uses the saved requests, so save your changes first.

| Setting | What it does |
| --- | --- |
| Rounds | Repeats the whole run up to 1000 times |
| Pause between requests | Waits so many milliseconds after each request |
| Stop at the first failure | Ends the run when a request fails |

## What counts as a failure

A request fails when:

- there is no response,
- a check or test fails, or
- a value could not be captured.

!!! tip

    A status such as 404 or 500 alone is not a failure, because it may be just what you expect. Add a check for the status to every request that matters.

Each failed check is listed below its request. **↗** opens the request in a new tab, with the response it got in the run.

## Requests that build on each other

Requests run in the order they have in the sidebar, and a value that one [captures](checks.md#capture-values) is there for the next. So you can log in, create something, change it and delete it again in one run. Drag the requests into the right order.
