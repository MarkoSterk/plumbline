---
render_macros: true
---
{#- mike adds the version to site_url: /0.2.0 for a release, /dev for main. -#}
{%- set version = config.site_url.rstrip("/").split("/")[-1] %}
{%- set released = version.replace(".", "").isdigit() %}
{%- set latest = "https://plumbline.markosterk.com/latest/guide/install/" %}
# Install Plumbline

Plumbline has an installer for 64-bit Windows. On macOS and Linux you can [run it from source](../developers/index.md).

## Install on Windows

{% if released -%}
[Download Plumbline {{ version }}](https://github.com/MarkoSterk/plumbline/releases/download/v{{ version }}/PlumblineSetup-{{ version }}.exe){ .md-button .md-button--primary }

1. Download the installer, `PlumblineSetup-{{ version }}.exe`, with the button above.
{%- else -%}
!!! warning "You are reading about the development version"

    These pages can describe changes that are not released yet, and there is no installer for them. Get the installer on the [page of the latest release]({{ latest }}).

1. Download the installer from the [page of the latest release]({{ latest }}).
{%- endif %}
2. Open the file and choose whether to install it only for you or for everyone on the computer. Installing for everyone needs administrator rights.
3. Follow the steps. You can choose the folder and whether you want a shortcut on the desktop.
4. Start **Plumbline** from the Start menu.

!!! note "Windows may show a warning"

    The installer is not signed with a certificate, so Windows SmartScreen can say that it protected your PC. If you downloaded the file with the link on this page, choose **More info** and then **Run anyway**.

Plumbline starts with an empty workspace. Continue with [your first request](first-request.md).

## Update

Download and run the installer of the newer version. It replaces the program and keeps your data. The [release notes](../release-notes.md) say what changed.

## Use an older version

Every version stays available with its own installer:

1. Choose the version in the list at the top of this page, next to the title, and download its installer with the button. The installers are also in the [list of all releases](https://github.com/MarkoSterk/plumbline/releases), under **Assets**.
2. Close Plumbline and run the installer. You don't need to uninstall the newer version. The installer asks before it replaces it, and your data stays.
3. Start Plumbline.

Only one version can be installed at a time.

### If it says that your data was used by a newer version

Some updates change how Plumbline stores data, and a version from before such an update cannot read it. It then says so and changes nothing. You can install the newer version again and continue as before.

Or continue with the copy that Plumbline made right before the update. It does not have what you changed after that:

1. Close Plumbline and open the folder `%APPDATA%\Plumbline`.
2. Rename `plumbline.db`, for example to `plumbline-newer.db`. Keep it: the newer version needs it if you want to go back.
3. Rename the copy that the message names, such as `plumbline-before-update-03.00.db`, to `plumbline.db`.

!!! tip "Take your current work along"

    Before you go back, [export everything](import-export.md#export-everything) in the newer version. You can then import it in the older one, unless the older version does not know something in it.

## Uninstall

Uninstall Plumbline in the Windows settings, under **Apps**. Your data stays in `%APPDATA%\Plumbline`, so that you can install the program again later and continue. If you don't need it any more, delete that folder too.
