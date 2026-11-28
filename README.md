# XLuke44's Alpha Quit Button 1.0

Dedicated mod for **Minecraft Alpha 1.1.2_01** that adds **Quit Game** button to the main menu.

## Compilation Support

**Linux only.** Other operating systems are not supported.

## Dependencies and Compilation

The mod requires a JDK (version 9 or newer) and Python 3 to compile.

Due to licensing restrictions, the Minecraft JAR cannot be redistributed with this project.

To compile the mod yourself, you must own a copy of Minecraft and obtain the original client JAR:

1. Use Minecraft launcher to download **Minecraft Alpha 1.1.2_01**.
2. Place the downloaded client JAR in the `INPUT` directory.
3. Rename it to `minecraft-a1.1.2_01-client.jar`.
4. Run the compilation script:

```bash
./compile.bash
```

The compiled mod will be created in the `build` directory.

## Installation

The mod requires **Risugami ModLoader 1.1 for Minecraft Alpha 1.1.2_01**.

In PrismLauncher, install ModLoader first, then add `XLuke44sAlphaQuitButton-1.0.zip` through **Edit Instance → Version → Add to Minecraft.jar**.

The mod must be added after ModLoader. Do not place the ZIP in the regular `mods` directory.

Click **Quit Game** on the main menu to exit Minecraft.

## Scripts

- `build.bash` – Compiles the mod and creates the Jar Mod ZIP.
- `clean.bash` – Deletes the build directory.
- `compile.bash` – Runs `clean.bash` followed by `build.bash`.
