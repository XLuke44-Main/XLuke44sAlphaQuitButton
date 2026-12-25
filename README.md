# XLuke44's Alpha Quit Button

Dedicated Risugami's Modloader Mod For Minecraft Alpha 1.1.2_01 That adds Quit Game button to the main menu.

## Compilation Support

**Linux only.** Other operating systems are not supported.

## Compilation

Due to licensing restrictions, minecraft jar cannot be redistributed with this project.

To compile the mod:

1. Legally obtain the original **Minecraft Alpha 1.1.2_01** client jar.
2. Place it in the `inputs` directory.
3. Rename it to `minecraft-a1.1.2_01-client.jar`.
4. Run the compilation script:

```bash
./compile.bash
```

The compiled mod is generated at `build/XLuke44sAlphaQuitButton-1.1.zip`.

## Installation

Install the compiled zip through Prism Launcher's **Add to Minecraft.jar** feature.

## Scripts

- `build.bash` – Builds the project.
- `clean.bash` – Deletes the build directory.
- `compile.bash` – Runs `clean.bash` followed by `build.bash`.
