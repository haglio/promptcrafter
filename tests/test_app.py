from __future__ import annotations

import copy

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QGroupBox,
    QLabel,
    QPushButton,
    QRadioButton,
    QSlider,
    QWidget,
)
from shared_ui.colors import TEXT_SECONDARY
from shared_ui.icons import icon_pixmap, qt_icon
from shared_ui.palette import PREVIEW_INK
from shared_ui.preview import Preview
from shared_ui.tick_control import TickControl
from shared_ui.toggle_switch import ToggleSwitch

from promptcrafter.app import PromptCrafterWindow
from promptcrafter.types import Control, DisabledOrHiddenBy, Option, Schema, Section, Submenu
from tests.fixtures.sample_schema import SAMPLE_SCHEMA


@pytest.fixture
def app(qtbot):
    window = PromptCrafterWindow(SAMPLE_SCHEMA)
    qtbot.addWidget(window)
    window.show()
    return window


@pytest.fixture
def window_with_a_switch(qtbot):
    def build(initially_selected_options=None):
        schema = copy.deepcopy(SAMPLE_SCHEMA)
        schema.sections[1].controls.insert(0, Control(
            id="texture pack", text="texture pack", kind="switch",
            initially_selected_options=initially_selected_options,
            options=[Option(id="oak", text="oak"), Option(id="pine", text="pine")],
        ))
        window = PromptCrafterWindow(schema)
        qtbot.addWidget(window)
        window.show()
        return window

    return build




def find_tick(container, label, *, required=True):
    for cb in (found for found in container.findChildren(QWidget) if isinstance(found, (QCheckBox, ToggleSwitch))):
        if cb.text() == label or cb.accessibleName() == label:
            return cb
    if required:
        raise AssertionError(f"No QCheckBox with label '{label}'")
    return None


def query_tick(container, label):
    return find_tick(container, label, required=False)


def find_radio(container, label, *, required=True):
    for rb in container.findChildren(QRadioButton):
        if rb.text() == label:
            return rb
    if required:
        raise AssertionError(f"No QRadioButton with label '{label}'")
    return None


def query_radio(container, label):
    return find_radio(container, label, required=False)


def find_section(app, heading_text, *, required=True):
    for gb in app.findChildren(QGroupBox):
        if gb.title() == heading_text:
            return gb
    if required:
        raise AssertionError(f"No section with heading '{heading_text}'")
    return None


def query_section(app, heading_text):
    return find_section(app, heading_text, required=False)


def one_controls_container(app, control_id):
    for widget in app.findChildren(QWidget):
        if widget.property("control_id") == control_id:
            return widget
    raise AssertionError(f"No control container for '{control_id}'")


def find_slider(container):
    sliders = container.findChildren(QSlider)
    return sliders[0] if sliders else None


def find_weight_reset(container):
    for btn in container.findChildren(QPushButton):
        if btn.objectName() == "weight_reset" and not btn.isHidden():
            return btn
    return None


def _drawn(icon) -> bytes:
    image = icon.pixmap(16, 16).toImage()
    return bytes(image.constBits())


def find_mode_button(prompt):
    for btn in prompt.parent().findChildren(QPushButton):
        if btn.objectName().startswith("mode_toggle_"):
            return btn
    raise AssertionError("No mode button beside the prompt")


def find_copy_button(container):
    for btn in container.findChildren(QPushButton):
        if btn.objectName() == "copy_button":
            return btn
    raise AssertionError("No copy button in this container")


def find_label_widget(container, label_text):
    for lbl in container.findChildren(QLabel):
        if label_text in lbl.text():
            return lbl
    return None


_A_PREVIEW = Preview(feature="the copy button's new mark")


class TestPreview:
    def test_a_preview_is_titled_for_the_feature_it_demos(self, qtbot):
        window = PromptCrafterWindow(SAMPLE_SCHEMA, preview=_A_PREVIEW)
        qtbot.addWidget(window)

        assert window.windowTitle() == "PromptCrafter — preview of the copy button's new mark"

    def test_a_previews_name_at_the_top_is_drawn_in_the_preview_ink_and_says_what_it_demos(self, qtbot):
        window = PromptCrafterWindow(SAMPLE_SCHEMA, preview=_A_PREVIEW)
        qtbot.addWidget(window)
        window.show()
        name = find_label_widget(window, "PromptCrafter")
        name.ensurePolished()

        ink = name.palette().color(name.foregroundRole())
        assert (ink.red(), ink.green(), ink.blue()) == PREVIEW_INK
        assert name.toolTip() == window.windowTitle()


class TestUpdatingPrompts:
    def test_renders_shell_on_first_load(self, app):
        assert app.windowTitle() == "PromptCrafter"
        assert app.positive_prompt.toPlainText() == "space robo dino demon monster"
        assert app.negative_prompt.toPlainText() == "no clutter, blurry"

    def test_updates_positive_prompt_when_controls_change(self, qtbot, app):
        find_radio(app, "bone").click()
        find_radio(app, "towering").click()
        find_tick(app, "wings").click()
        find_radio(app, "mechanical").click()

        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, outline towering, bone armor, mechanical wings"
        )

    def test_updates_negative_prompt_when_controls_change(self, qtbot, app):
        find_tick(app, "extra limbs").click()

        assert app.negative_prompt.toPlainText() == "no clutter, blurry, extra limbs"

    def test_updates_positive_prompt_from_an_and_commas_adj_control(self, qtbot, app):
        find_tick(one_controls_container(app, "material vibe"), "crystalline").click()

        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, crystalline material vibe"
        )

    def test_updates_negative_prompt_when_hidden_opposite_source_selected(self, qtbot, app):
        assert app.negative_prompt.toPlainText() == "no clutter, blurry"
        find_radio(app, "hot").click()
        assert app.negative_prompt.toPlainText() == "no clutter, blurry, cold"

    def test_a_hidden_opposite_control_builds_no_widget_of_its_own(self, app):
        assert query_tick(app, "cold") is None
        assert "neg-temperature-opposite" in app.state.controls

    def test_clicking_the_chosen_radio_again_clears_it_the_one_gesture_for_that_since_qt_radios_have_none(self, qtbot, app):
        find_radio(app, "bone").click()
        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, bone armor"

        find_radio(app, "bone").click()

        assert app.positive_prompt.toPlainText() == "space robo dino demon monster"
        assert not find_radio(app, "bone").isChecked()


class TestSwitchControls:
    def test_keeps_multi_option_switchs_off_initially(self, window_with_a_switch):
        window = window_with_a_switch(initially_selected_options=["oak"])

        switch = find_tick(window, "texture pack")
        assert not switch.isChecked()
        assert query_tick(window, "oak") is None
        assert window.positive_prompt.toPlainText() == "space robo dino demon monster"

    def test_shows_options_when_switch_turned_on(self, window_with_a_switch):
        window = window_with_a_switch()

        assert query_tick(window, "oak") is None
        find_tick(window, "texture pack").click()

        assert find_tick(window, "oak").isChecked()
        assert find_tick(window, "pine").isChecked()
        assert window.positive_prompt.toPlainText() == "space robo dino demon monster, oak, pine"

    def test_an_option_another_hides_is_left_out_of_the_list_a_switch_shows(self, qtbot):
        schema = copy.deepcopy(SAMPLE_SCHEMA)
        schema.sections[1].controls.insert(0, Control(
            id="texture pack", text="texture pack", kind="switch",
            initially_selected_options=["oak"],
            options=[Option(id="oak", text="oak"),
                     Option(id="pine", text="pine", hidden_bys=[DisabledOrHiddenBy(option_id="oak")])],
        ))
        window = PromptCrafterWindow(schema)
        qtbot.addWidget(window)

        find_tick(window, "texture pack").click()

        assert find_tick(window, "oak").isChecked()
        assert query_tick(window, "pine") is None

    def test_uses_initial_option_defaults_when_turned_on(self, window_with_a_switch):
        window = window_with_a_switch(initially_selected_options=["oak"])

        find_tick(window, "texture pack").click()

        assert find_tick(window, "oak").isChecked()
        assert not find_tick(window, "pine").isChecked()
        assert window.positive_prompt.toPlainText() == "space robo dino demon monster, oak"

    def test_preserves_narrowed_selection_across_off_on(self, window_with_a_switch):
        window = window_with_a_switch()

        find_tick(window, "texture pack").click()
        find_tick(window, "pine").click()
        find_tick(window, "texture pack").click()
        find_tick(window, "texture pack").click()

        assert find_tick(window, "oak").isChecked()
        assert not find_tick(window, "pine").isChecked()
        assert window.positive_prompt.toPlainText() == "space robo dino demon monster, oak"


class TestRebuilding:
    def test_a_rebuild_leaves_one_widget_per_section(self, qtbot, app):
        titles = sorted(gb.title() for gb in app.findChildren(QGroupBox))
        assert titles

        for _ in range(4):
            app._rebuild()

        assert sorted(gb.title() for gb in app.findChildren(QGroupBox)) == titles

    def test_a_click_rebuilds_the_window_so_a_container_fetched_before_it_is_stale(self, qtbot, app):
        before = one_controls_container(app, "eye color")

        find_radio(before, "green").click()

        assert one_controls_container(app, "eye color") is not before

    def test_a_rebuild_keeps_one_trailing_stretch(self, qtbot, app):
        before = app.sections_layout.count()

        app._rebuild()
        app._rebuild()

        assert app.sections_layout.count() == before


class TestSubmenus:

    def test_clicking_the_chosen_submenu_radio_again_clears_it(self, qtbot, app):
        find_tick(app, "wings").click()
        find_radio(app, "mechanical").click()
        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, mechanical wings"
        )

        find_radio(app, "mechanical").click()

        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, wings"

    def test_a_submenu_option_ticks_and_unticks(self, qtbot, app):
        find_tick(app, "tail").click()
        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, tail"

        find_tick(app, "barbed").click()
        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, barbed tail"
        )

        find_tick(app, "barbed").click()

        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, tail"

    def test_an_or_prefixed_submenu_kind_builds_radios_whatever_follows_the_or_since_nothing_validates_a_submenu_kind(self, qtbot):
        schema = Schema(sections=[Section(id="grove", text="grove", controls=[
            Control(id="bough", text="bough", kind="and-commas",
                    initially_selected_options=["knot"], options=[
                        Option(id="knot", text="knot", submenu=Submenu(
                            kind="or", options=[Option(id="burl", text="burl")])),
                    ]),
        ])])
        window = PromptCrafterWindow(schema)
        qtbot.addWidget(window)

        assert query_radio(window, "burl") is not None
        assert query_tick(window, "burl") is None

    def test_a_submenu_keeps_the_options_the_click_did_not_touch(self, qtbot, app):
        find_tick(app, "antennae").click()
        find_tick(app, "arched").click()
        find_tick(app, "flared").click()

        find_tick(app, "arched").click()

        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, antennae flared"
        )


class TestDisablingAndHiding:
    def test_disabled_bys_at_section_level(self, qtbot, app):
        section = find_section(app, "section disabled target")
        assert section.isEnabled()

        find_tick(app, "is portrait").click()

        section = find_section(app, "section disabled target")
        assert not section.isEnabled()

    def test_disabled_bys_at_control_level(self, qtbot, app):
        modes = find_section(app, "modes")
        assert find_radio(modes, "low").isEnabled()

        find_tick(app, "is portrait").click()

        modes = find_section(app, "modes")
        assert not find_radio(modes, "low").isEnabled()

    def test_disabled_bys_at_option_level(self, qtbot, app):
        modes = find_section(app, "modes")
        assert find_radio(modes, "floating").isEnabled()

        find_tick(app, "is portrait").click()

        modes = find_section(app, "modes")
        assert not find_radio(modes, "floating").isEnabled()

    def test_hidden_bys_at_section_level(self, qtbot, app):
        assert query_section(app, "section hidden target") is not None

        find_tick(app, "is portrait").click()

        assert query_section(app, "section hidden target") is None

    def test_hidden_bys_at_control_level(self, qtbot, app):
        modes = find_section(app, "modes")
        assert find_label_widget(modes, "portrait focus") is not None

        find_tick(app, "is portrait").click()

        modes = find_section(app, "modes")
        assert find_label_widget(modes, "portrait focus") is None

    def test_hidden_bys_at_option_level(self, qtbot, app):
        modes = find_section(app, "modes")
        assert query_radio(modes, "airborne") is not None

        find_tick(app, "is portrait").click()

        modes = find_section(app, "modes")
        assert query_radio(modes, "airborne") is None

    def test_revealed_bys_at_section_level(self, qtbot, app):
        assert query_section(app, "portrait extras") is None

        find_tick(app, "is portrait").click()

        assert query_section(app, "portrait extras") is not None

    def test_revealed_bys_at_control_level(self, qtbot, app):
        modes = find_section(app, "modes")
        assert find_label_widget(modes, "portrait pose") is None

        find_tick(app, "is portrait").click()

        modes = find_section(app, "modes")
        assert find_label_widget(modes, "portrait pose") is not None

    def test_revealed_bys_keyed_by_an_option_rather_than_a_control(self, qtbot, app):
        modes = find_section(app, "modes")
        assert find_label_widget(modes, "heat haze") is None

        find_radio(app, "hot").click()

        modes = find_section(app, "modes")
        assert find_label_widget(modes, "heat haze") is not None

    def test_revealed_bys_at_option_level(self, qtbot, app):
        modes = find_section(app, "modes")
        assert query_radio(modes, "close crop") is None

        find_tick(app, "is portrait").click()

        modes = find_section(app, "modes")
        assert query_radio(modes, "close crop") is not None


class TestPluralityInLabels:
    def test_shows_plural_section_label(self, qtbot, app):
        assert query_section(app, "accent") is not None
        find_radio(app, "two").click()
        assert query_section(app, "accents") is not None
        assert query_section(app, "accent") is None

    def test_shows_plural_control_label(self, qtbot, app):
        assert find_label_widget(app, "stance") is not None
        find_radio(app, "two").click()
        assert find_label_widget(app, "stances") is not None

    def test_shows_plural_option_label(self, qtbot, app):
        assert query_radio(app, "hero") is not None
        find_radio(app, "two").click()
        assert query_radio(app, "heroes") is not None

    def test_global_substitutions_in_labels(self, qtbot, app):
        section = find_section(app, "torso references")
        assert find_label_widget(section, "torso mentions") is not None
        assert find_tick(section, "torso badge") is not None

        find_tick(app, "thorax mode").click()

        section = find_section(app, "thorax references")
        assert query_section(app, "torso references") is None
        assert find_label_widget(section, "thorax mentions") is not None
        assert find_tick(section, "thorax badge") is not None
        assert find_tick(section, "thoraces") is not None

        find_tick(section, "thorax badge").click()
        find_tick(section, "thoraces").click()

        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, replace thorax terminology, thorax badge, thoraces"
        )


class TestTemplateLabels:
    def test_an_option_label_follows_the_control_its_template_references(self, qtbot, app):
        assert query_radio(one_controls_container(app, "echoes"), "loud as") is not None

        find_radio(app, "hero").click()

        assert query_radio(one_controls_container(app, "echoes"), "loud as hero") is not None


class TestWeights:
    def test_control_weight_lowers_below_1(self, qtbot, app):
        find_radio(app, "bone").click()
        app.state.controls["armor"].weight = 0.6
        app._rebuild()

        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, (bone armor:0.6)"

    def test_section_weight_raises_above_1(self, qtbot, app):
        app.state.sections["negative modes"].weight = 2.5
        app._rebuild()

        assert app.negative_prompt.toPlainText() == "(no clutter:2.5), blurry"

    def test_the_control_slider_sets_the_controls_weight(self, qtbot, app):
        find_radio(app, "bone").click()

        find_slider(one_controls_container(app, "armor")).setValue(24)

        assert app.state.controls["armor"].weight == 2.4
        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, (bone armor:2.4)"
        )

    def test_the_section_slider_sets_the_sections_weight(self, qtbot, app):
        find_slider(find_section(app, "negative modes")).setValue(15)

        assert app.state.sections["negative modes"].weight == 1.5
        assert app.negative_prompt.toPlainText() == "(no clutter:1.5), blurry"

    def test_no_section_slider_when_no_selection(self, app):
        section = find_section(app, "details")
        assert find_slider(section) is None

    def test_no_control_slider_when_no_selection(self, app):
        assert find_slider(one_controls_container(app, "armor")) is None

    def test_section_weight_reset_button_appears(self, qtbot, app):
        section = find_section(app, "negative modes")
        assert find_weight_reset(section) is None

        app.state.sections["negative modes"].weight = 2.5
        app._rebuild()

        section = find_section(app, "negative modes")
        assert find_weight_reset(section) is not None

    def test_section_weight_reset_restores_to_1(self, qtbot, app):
        app.state.sections["negative modes"].weight = 2.5
        app._rebuild()
        assert app.negative_prompt.toPlainText() == "(no clutter:2.5), blurry"

        section = find_section(app, "negative modes")
        find_weight_reset(section).click()

        assert app.negative_prompt.toPlainText() == "no clutter, blurry"
        section = find_section(app, "negative modes")
        assert find_weight_reset(section) is None

    def test_the_weight_reset_wears_the_familys_undo_arrow(self, qtbot, app):
        app.state.sections["negative modes"].weight = 2.5
        app._rebuild()

        reset = find_weight_reset(find_section(app, "negative modes"))
        assert _drawn(reset.icon()) == _drawn(qt_icon("undo_arrow"))

    def test_control_weight_reset_restores_to_1(self, qtbot, app):
        find_radio(app, "bone").click()
        app.state.controls["armor"].weight = 2.0
        app._rebuild()
        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, (bone armor:2.0)"

        reset = None
        for btn in app.findChildren(QPushButton):
            if btn.objectName() == "weight_reset" and not btn.isHidden():
                parent = btn.parent()
                while parent:
                    cid = parent.property("control_id")
                    if cid == "armor":
                        reset = btn
                        break
                    parent = parent.parent()
                if reset:
                    break
        assert reset is not None
        reset.click()

        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, bone armor"


class TestGlobalSelector:

    def _click_the_switch(self, app):
        find_tick(one_controls_container(app, "colorize"), "colorize").click()

    def _choose(self, app, option_label):
        find_radio(one_controls_container(app, "colorize"), option_label).click()

    def test_a_window_wide_search_finds_another_controls_green_while_the_selector_has_built_none(self, app):
        assert query_radio(one_controls_container(app, "colorize"), "green") is None
        assert query_radio(app, "green") is not None

    def test_hides_options_while_off(self, app):
        colorize = one_controls_container(app, "colorize")

        assert not find_tick(colorize, "colorize").isChecked()
        assert query_radio(colorize, "green") is None
        assert query_radio(colorize, "black") is None

    def test_shows_options_when_turned_on(self, app):
        self._click_the_switch(app)

        colorize = one_controls_container(app, "colorize")
        assert find_tick(colorize, "colorize").isChecked()
        assert find_radio(colorize, "green").isEnabled()
        assert find_radio(colorize, "black").isEnabled()

    def test_selects_the_same_option_in_every_other_control(self, app):
        self._click_the_switch(app)
        self._choose(app, "green")

        assert find_radio(one_controls_container(app, "eye color"), "green").isChecked()
        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, green, green tinted render style"
        )

    def test_reaches_options_that_contain_the_chosen_id_as_a_word(self, app):
        self._click_the_switch(app)
        self._choose(app, "green")

        assert find_tick(one_controls_container(app, "render style"), "green tinted").isChecked()

    def test_choosing_another_option_releases_the_first(self, app):
        self._click_the_switch(app)
        self._choose(app, "green")
        self._choose(app, "black")

        assert find_radio(one_controls_container(app, "eye color"), "black").isChecked()
        assert not find_radio(one_controls_container(app, "eye color"), "green").isChecked()
        assert not find_tick(one_controls_container(app, "render style"), "green tinted").isChecked()
        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, black, black and white render style"
        )

    def test_turning_it_off_clears_everything_it_selected(self, app):
        self._click_the_switch(app)
        self._choose(app, "green")
        self._click_the_switch(app)

        assert not find_radio(one_controls_container(app, "eye color"), "green").isChecked()
        assert not find_tick(one_controls_container(app, "render style"), "green tinted").isChecked()
        assert app.positive_prompt.toPlainText() == "space robo dino demon monster"


class TestPromptMode:
    def test_manual_hands_the_prompt_over(self, app):
        assert app.positive_prompt.isReadOnly()

        find_mode_button(app.positive_prompt).click()

        assert app.state.mode_by_target["positive"] == "manual"
        assert not app.positive_prompt.isReadOnly()

    def test_the_button_names_the_mode_it_switches_to_after_a_switch(self, app):
        button = find_mode_button(app.positive_prompt)

        button.click()

        assert button.text() == "auto"
        assert button.objectName() == "mode_toggle_manual"
        button.click()
        assert button.text() == "manual"
        assert button.objectName() == "mode_toggle_auto"

    def test_manual_leaves_what_was_typed_alone(self, app):
        find_mode_button(app.positive_prompt).click()
        app.positive_prompt.setPlainText("a prompt of my own")

        find_radio(app, "bone").click()

        assert app.positive_prompt.toPlainText() == "a prompt of my own"

    def test_auto_takes_the_prompt_back_and_rewrites_it(self, app):
        button = find_mode_button(app.positive_prompt)
        button.click()
        app.positive_prompt.setPlainText("a prompt of my own")
        find_radio(app, "bone").click()

        button.click()

        assert app.positive_prompt.isReadOnly()
        assert app.positive_prompt.toPlainText() == "space robo dino demon monster, bone armor"

    def test_each_prompt_switches_on_its_own(self, app):
        find_mode_button(app.positive_prompt).click()

        assert app.state.mode_by_target["negative"] == "auto"
        assert app.negative_prompt.isReadOnly()

    def test_the_negative_button_switches_the_negative_prompt(self, app):
        find_mode_button(app.negative_prompt).click()

        assert app.state.mode_by_target["negative"] == "manual"
        assert app.state.mode_by_target["positive"] == "auto"
        assert not app.negative_prompt.isReadOnly()
        assert app.positive_prompt.isReadOnly()


class TestCopying:
    @pytest.fixture(autouse=True)
    def _the_clipboard_one_object_for_the_whole_process_holds_nothing_a_test_expects(self, app):
        QApplication.clipboard().setText("nothing has been copied yet")

    def test_the_copy_button_copies_the_prompt_beside_it(self, app):
        find_radio(app, "bone").click()

        find_copy_button(app.positive_prompt.parent()).click()

        assert QApplication.clipboard().text() == "space robo dino demon monster, bone armor"

    def test_a_copy_button_shows_the_check_mark_for_about_a_second_and_then_the_copy_mark_again(self, app):
        button = find_copy_button(app.positive_prompt.parent())
        side = button.iconSize().width()
        before = button.icon().pixmap(side, side).toImage()

        button.click()
        shown = button.icon().pixmap(side, side).toImage()
        back, = button.findChildren(QTimer)
        back.timeout.emit()

        assert shown == icon_pixmap("check", side, TEXT_SECONDARY).toImage()
        assert button.icon().pixmap(side, side).toImage() == before

    def test_each_prompt_has_its_own_copy_button(self, app):
        find_copy_button(app.negative_prompt.parent()).click()

        assert QApplication.clipboard().text() == "no clutter, blurry"

    def test_a_sections_copy_button_copies_that_sections_prompt(self, app):
        find_copy_button(find_section(app, "negative modes")).click()

        assert QApplication.clipboard().text() == "no clutter"

    def test_the_section_copy_takes_its_target_from_the_section(self, app):
        app._copy_section_prompt("negative modes")

        assert QApplication.clipboard().text() == "no clutter"

    def test_the_section_copy_reads_past_a_section_that_names_no_target(self, qtbot):
        schema = Schema(sections=[
            Section(id="zonk", text="zonk", controls=[
                Control(id="quaffle", text="quaffle", kind="switch",
                        initially_selected_options=True),
            ]),
            Section(id="zonk", text="zonk", prompt_target="negative", controls=[
                Control(id="snitch", text="snitch", kind="switch",
                        initially_selected_options=True),
            ]),
        ])
        window = PromptCrafterWindow(schema)
        qtbot.addWidget(window)

        window._copy_section_prompt("zonk")

        assert QApplication.clipboard().text() == ""

    def test_the_section_copy_leaves_the_other_sections_out(self, app):
        find_radio(app, "bone").click()
        find_radio(one_controls_container(app, "eye color"), "green").click()

        app._copy_section_prompt("subject-core")

        assert app.positive_prompt.toPlainText() == (
            "space robo dino demon monster, bone armor, green"
        )
        assert QApplication.clipboard().text() == "space robo dino demon monster, bone armor"


def test_option_ticks_are_the_familys_tick_control_not_a_plain_qcheckbox_whose_styled_indicator_draws_as_a_down_caret(app):
    option_ticks = app.findChildren(QCheckBox)
    assert option_ticks
    assert all(isinstance(cb, TickControl) for cb in option_ticks)


def test_the_on_off_controls_are_the_familys_switch(app):
    switches = {switch.text() for switch in app.findChildren(ToggleSwitch)}
    assert switches == {"colorize", "is portrait", "thorax mode", "negative-switch"}
