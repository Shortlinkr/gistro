# Gistro

A simple, beginner-friendly guide to installing Linux on a Chromebook and downloading, setting up, and using Gistro Browser.

## Part 1: Setting Up Linux on Your Chromebook

Before you can install Gistro Browser, you need to enable Linux on your Chromebook. Don't worry if you've never used Linux before\! Follow these steps carefully.

### Step 1: Open Chromebook Settings

1. Turn on your Chromebook and sign in.
2. Click the clock in the bottom-right corner of your screen.
3. Click the Settings gear icon.
4. In the left sidebar, look for Advanced and click it.
5. Find Developers and click it.

### Step 2: Turn On Linux

1. Look for Linux development environment.
2. Click Turn On.
3. A setup window will appear. Click Next.
4. Choose a username. You can leave the default username if you want.
5. Leave the recommended disk size selected.
6. Click Install.

Your Chromebook will now download and install Linux. This may take several minutes, so be patient.

### Step 3: Open the Linux Terminal

Once Linux finishes installing:

1. Click the Chromebook Launcher (the circle icon in the bottom-left corner).
2. Search for Terminal.
3. Click the Terminal app to open it.

A black or dark window with text will appear. This is where you'll enter commands to install and run Gistro.

Important: You don't need to understand the commands. Just copy and paste them exactly as shown.

### Step 4: Update Linux

Before installing Gistro, update your Linux environment.

Copy this command:

bash

```bash
sudo apt update && sudo apt upgrade -y
```

Paste it into the Terminal and press Enter.

If Linux asks for confirmation, follow the instructions on screen. Wait until the update finishes.

Congratulations\! Linux is now installed and ready to use.

## Part 2: Installing Gistro Browser

Now that Linux is ready, let's install Gistro.

### Step 1: Download the Script

1. Download the `gistro.py` file.
2. Open your Chromebook's Files app.
3. Find the downloaded `gistro.py` file.
4. Open the Linux files folder.
5. Drag `gistro.py` into the Linux files folder.

Make sure the file is directly inside Linux files, not in another folder.

### Step 2: Install Dependencies

Dependencies are additional programs that Gistro needs to work.

Open your Linux Terminal and copy and paste this command:

bash

```bash
sudo apt update && sudo apt install -y wget2 python3-pyqt6 python3-pyqt6.qtwebengine
```

Press Enter and wait for the installation to finish.

This installs everything Gistro needs to run.

### Step 3: Start Gistro Browser

Once everything has installed, enter this command into your Linux Terminal:

bash

```bash
python3 gistro.py
```

Press Enter.

Gistro Browser should now launch\!

## Part 3: Using Gistro Browser

After installation, you can start Gistro whenever you want.

### How to Open Gistro

1. Open your Chromebook's Launcher.
2. Open the Terminal app.
3. Type:

bash

```bash
python3 gistro.py
```

4. Press Enter.

Gistro Browser will open.

### Important Things to Remember

- You only need to install Linux once.
- You only need to install Gistro's dependencies once, unless you reset your Linux environment.
- Keep `gistro.py` inside your Linux files folder.
- If Gistro is closed, you can launch it again using the Terminal command.
- If you delete or reset your Linux environment, you will need to set everything up again.

## Troubleshooting

Linux development environment isn't showing up?

Make sure your Chromebook supports Linux development environment (Crostini). Some school- or work-managed Chromebooks may have Linux disabled by their administrator.

The Terminal says it cannot find `gistro.py`?

Make sure `gistro.py` is inside the Linux files folder and that you are running the command from that folder.

Gistro won't open?

Try running the dependency installation command again:

bash

```bash
sudo apt install -y wget2 python3-pyqt6 python3-pyqt6.qtwebengine
```

Then try launching Gistro again:

bash

```bash
python3 gistro.py
```

That's it\! You have successfully installed Linux on your Chromebook and set up Gistro Browser. Enjoy browsing\!
