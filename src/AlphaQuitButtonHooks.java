public final class AlphaQuitButtonHooks {
    private static final int OPTIONS_BUTTON_INDEX = 3;
    private static final int QUIT_BUTTON_ID = 4;
    private static final int BUTTON_WIDTH = 98;
    private static final int BUTTON_HEIGHT = 20;
    private static final int BUTTON_GAP = 4;

    private AlphaQuitButtonHooks() {
    }
    @SuppressWarnings("unchecked")
    public static void initializeMainMenu(cx menu) {
        fk optionsButton = (fk) menu.e.get(OPTIONS_BUTTON_INDEX);
        int center = menu.c / 2;
        int buttonY = menu.d / 4 + 132;

        optionsButton.c = center - (BUTTON_WIDTH + BUTTON_GAP / 2);
        optionsButton.a = BUTTON_WIDTH;

        menu.e.add(new fk(
                QUIT_BUTTON_ID,
                center + BUTTON_GAP / 2,
                buttonY,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                "Quit game"));
    }
    public static void handleMainMenuButton(cx menu, fk button) {
        if (button.f != QUIT_BUTTON_ID) {
            return;
        }
        menu.b.d();
        System.exit(0);
    }
}
