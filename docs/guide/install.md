# Install Plumbline

Plumbline has an installer for 64-bit Windows. On macOS and Linux you can [run it from source](../developers/index.md).

## Install on Windows

1. Download the installer, `PlumblineSetup-` with the version in its name, from the [latest release](https://github.com/MarkoSterk/plumbline/releases/latest). It is under **Assets**.
2. Open the file and choose whether to install it only for you or for everyone on the computer. Installing for everyone needs administrator rights.
3. Follow the steps. You can choose the folder and whether you want a shortcut on the desktop.
4. Start **Plumbline** from the Start menu.

!!! note "Windows may show a warning"

    The installer is not signed with a certificate, so Windows SmartScreen can say that it protected your PC. If you downloaded the file from the releases page above, choose **More info** and then **Run anyway**.

Plumbline starts with an empty workspace. Continue with [your first request](first-request.md).

## Update

Download and run the installer of the newer version. It replaces the program and keeps your data.

## Use an older version

Every version stays available with its own installer:

1. Find the version in the [list of all releases](https://github.com/MarkoSterk/plumbline/releases) and download its installer, under **Assets**.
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
