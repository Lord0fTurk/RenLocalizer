// Settings: general, the translation service, the games, the connection.
//
// Settings only few people need are shown when the developer settings are on, or
// when their value was changed (AppBackend.shownAdvanced, GameOptions does the
// same for the games). Names that are not defined in this file (root, navIndex,
// showToast(), the dialogs) belong to Main.qml and resolve through the component
// that instantiates this one.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

Item {
    id: pageSettings
    // Used by Main.qml
    property alias uiLanguageCombo: uiLanguageCombo
    Layout.fillWidth: true
    Layout.fillHeight: true

    property int settingsSubTab: 0       // 0 general, 1 translation service, 2 games, 3 connection
    property string enginePicked: ""
    readonly property string engineShown: enginePicked || appBackend.game.info.type || appBackend.game.engines[0].type
    // Read again when the switch is turned and when the page is opened
    readonly property var advanced: (appBackend.developerMode, visible, settingsSubTab, appBackend.shownAdvanced())
    function has(name) { return advanced.indexOf(name) >= 0 }
    readonly property bool batchFormats: ["local_llm", "openai", "deepseek", "openrouter"].indexOf(appBackend.selectedEngine) >= 0
    readonly property bool hyMtRow: appBackend.selectedEngine === "local_llm" && (has("ai_model_profile") || appBackend.hyMt2Active)

    // From the note on the Translate page: the switch itself, not just the page
    function showDeveloperSwitch() {
        settingsSubTab = 0
        navIndex = 1
        Qt.callLater(function() {
            var y = developerRow.mapToItem(body, 0, 0).y
            viewSettings.contentItem.contentY = Math.max(0, Math.min(y - 60, body.height - viewSettings.height))
            developerFlash.restart()
        })
    }

    component Section: Label {
        Layout.fillWidth: true; Layout.topMargin: 14
        color: Theme.txt; font.pixelSize: 16; font.weight: Font.DemiBold; wrapMode: Text.WordWrap
    }
    component Note: Label {
        Layout.fillWidth: true
        color: Theme.txt2; font.pixelSize: 12; wrapMode: Text.WordWrap
    }
    // A number set with a slider; shown is its value in words ("30 s")
    component SliderRow: SettingRow {
        id: sliderRow
        property string setting: ""
        property alias from: slider.from
        property alias to: slider.to
        property alias stepSize: slider.stepSize
        property real value: 0
        property string shown: String(Math.round(slider.value))
        readonly property real current: slider.value
        signal changed(real newValue)
        visible: pageSettings.has(setting)
        Label { text: sliderRow.shown; color: Theme.txt; font.pixelSize: 14; horizontalAlignment: Text.AlignRight; Layout.preferredWidth: 56 }
        RlSlider { id: slider; implicitWidth: 180; value: sliderRow.value; onMoved: sliderRow.changed(value) }
    }
    // Under every tab: more exists, and where to turn it on
    component HiddenNote: RowLayout {
        visible: !appBackend.developerMode
        Layout.fillWidth: true; Layout.topMargin: 6
        spacing: 12
        Icon { glyph: Icons.info; size: 16; color: Theme.txt2 }
        Note { text: appBackend.uiTrigger, appBackend.getTextWithDefault("advanced_note", "Some advanced settings are hidden. Turn on the developer settings to see them.") }
        QuietButton {
            link: true
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("advanced_note_open", "Developer settings")
            onClicked: pageSettings.showDeveloperSwitch()
        }
    }

    PageHeader {
        id: header
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        glyph: Icons.settings
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("nav_settings", "Settings")
        titleShown: false
        maxContentWidth: 720
        Row {
            spacing: 24
            Repeater {
                model: appBackend.uiTrigger, [
                    appBackend.getTextWithDefault("subtab_general", "General"),
                    appBackend.getTextWithDefault("subtab_ai", "Translation service"),
                    appBackend.getTextWithDefault("subtab_games", "Games"),
                    appBackend.getTextWithDefault("subtab_perf", "Connection")
                ]
                Button {
                    id: tab
                    required property int index
                    required property string modelData
                    readonly property bool active: pageSettings.settingsSubTab === index
                    objectName: "settingsTab_" + index
                    implicitHeight: 34
                    leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
                    topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                    text: modelData
                    onClicked: pageSettings.settingsSubTab = index
                    HoverHandler { cursorShape: Qt.PointingHandCursor }
                    background: Item {
                        Rectangle {
                            anchors.bottom: parent.bottom; width: parent.width; height: 2
                            color: tab.active ? Theme.txt : tab.visualFocus ? Theme.accent : "transparent"
                        }
                    }
                    contentItem: Label {
                        text: tab.text; color: tab.active || tab.hovered ? Theme.txt : Theme.txt2
                        font.pixelSize: 14; font.weight: tab.active ? Font.DemiBold : Font.Normal
                        verticalAlignment: Text.AlignVCenter
                    }
                }
            }
        }
    }

    ScrollView {
        id: viewSettings
        anchors.top: header.bottom; anchors.bottom: parent.bottom
        anchors.left: parent.left; anchors.right: parent.right
        clip: true
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical: RlScrollBar { view: viewSettings }
        Connections { target: pageSettings; function onSettingsSubTabChanged() { viewSettings.contentItem.contentY = 0 } }

        Item {
            id: body
            width: viewSettings.availableWidth
            implicitHeight: tabs.implicitHeight + 56

            ColumnLayout {
                id: tabs
                width: header.contentWidth
                x: (parent.width - width) / 2
                y: 20

                // ── General ──────────────────────────────────────────────
                ColumnLayout {
                    visible: pageSettings.settingsSubTab === 0
                    Layout.fillWidth: true
                    spacing: 14

                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("ui_language_label", "Language of the program")
                        RlCombo {
                            id: uiLanguageCombo
                            Layout.preferredWidth: 220
                            model: appBackend.getAvailableUILanguages()
                            textRole: "name"; valueRole: "code"
                            value: appBackend.uiTrigger, appBackend.getCurrentUILanguage() || "en"
                            onActivated: appBackend.setUILanguage(currentValue)
                        }
                    }
                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("theme_mode_label", "Theme")
                        QuietButton {
                            selected: Theme.themeMode === "obsidian"
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("theme_obsidian", "Dark")
                            onClicked: appBackend.setThemeMode("obsidian")
                        }
                        QuietButton {
                            selected: Theme.themeMode === "daylight"
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("theme_daylight", "Light")
                            onClicked: appBackend.setThemeMode("daylight")
                        }
                    }
                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("accent_preset_label", "Accent colour")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("accent_preset_hint", "Used on the main button and the progress bar.")
                        Repeater {
                            model: appBackend.uiTrigger, [
                                { id: "cyan_teal", ink: Theme.presetCyan, name: appBackend.getTextWithDefault("accent_cyan", "Cyan") },
                                { id: "emerald", ink: Theme.presetEmerald, name: appBackend.getTextWithDefault("accent_emerald", "Emerald") },
                                { id: "indigo", ink: Theme.presetIndigo, name: appBackend.getTextWithDefault("accent_indigo", "Indigo") },
                                { id: "amber", ink: Theme.presetAmber, name: appBackend.getTextWithDefault("accent_amber", "Amber") }
                            ]
                            Button {
                                id: swatch
                                required property var modelData
                                readonly property bool active: Theme.accentPreset === modelData.id
                                implicitWidth: 32; implicitHeight: 32
                                topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                                Accessible.name: modelData.name
                                ToolTip.visible: hovered; ToolTip.delay: 300; ToolTip.text: modelData.name
                                onClicked: appBackend.setAccentPreset(modelData.id)
                                background: Rectangle {
                                    radius: width / 2; color: "transparent"
                                    border.width: 2; border.color: swatch.active ? Theme.txt : swatch.visualFocus || swatch.hovered ? Theme.borderControl : "transparent"
                                    Rectangle { anchors.centerIn: parent; width: 20; height: 20; radius: 10; color: swatch.modelData.ink }
                                }
                                contentItem: Item {}
                            }
                        }
                    }
                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("enable_desktop_notifications_label", "Tell me when it is finished")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("enable_desktop_notifications_tooltip", "Shows a desktop notification when a translation ends or fails.")
                        RlSwitch { checked: appBackend.enableDesktopNotifications; onToggled: appBackend.enableDesktopNotifications = checked }
                    }
                    SettingRow {
                        id: developerRow
                        objectName: "developerRow"
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("developer_mode_label", "Developer settings")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("developer_mode_tooltip", "Some advanced settings are hidden. Turn this on to see them on these pages and in the options of each game, together with the Developer page and its reports.")
                        RlSwitch { objectName: "developerSwitch"; checked: appBackend.developerMode; onToggled: appBackend.developerMode = checked }
                    }

                    Section { text: appBackend.uiTrigger, appBackend.getTextWithDefault("app_updates_title", "Program") }
                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.updateHasNewVersion
                            ? appBackend.getTextWithDefault("update_available_badge", "Version {version} is available").replace("{version}", appBackend.updateLatestVersion)
                            : appBackend.getTextWithDefault("current_version_label", "RenLocalizer {version}").replace("{version}", appBackend.version)
                        hint: appBackend.uiTrigger, appBackend.updateHasNewVersion
                            ? appBackend.getTextWithDefault("current_version_label", "RenLocalizer {version}").replace("{version}", appBackend.version) : ""
                        QuietButton {
                            visible: !appBackend.updateHasNewVersion
                            glyph: Icons.download
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("check_updates_now_btn", "Check for updates")
                            onClicked: appBackend.openUpdateDialogFromSettings()
                        }
                        PrimaryButton {
                            visible: appBackend.updateHasNewVersion
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_now_btn", "Update now")
                            onClicked: appBackend.openUpdateDialogFromSettings()
                        }
                    }
                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("check_updates_startup_label", "Look for a new version at start")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("check_updates_startup_tooltip", "Asks GitHub when the program opens. Nothing is installed without asking you.")
                        RlSwitch { checked: appBackend.checkForUpdatesOnStartup; onToggled: appBackend.checkForUpdatesOnStartup = checked }
                    }
                    SettingRow {
                        objectName: "importOldAppsButton"
                        visible: appBackend.legacy.apps.length > 0
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("legacy_settings_row", "Settings of GodotLocalizer, UnityLocalizer or RPGMLocalizer")
                        QuietButton {
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("legacy_take", "Take over")
                            enabled: !isTranslating
                            onClicked: importOldAppsDialog.open()
                        }
                    }

                    Section { text: appBackend.uiTrigger, appBackend.getTextWithDefault("danger_zone_title", "Clean up") }
                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("clear_tm_title", "Forget earlier translations")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("clear_tm_desc", "Lines you translated before are asked from the service again. Translations inside games stay.")
                        QuietButton {
                            id: clearTmButton
                            // The cache holds paid work: the first click only arms the button.
                            property bool armed: false
                            danger: true
                            text: appBackend.uiTrigger, armed
                                ? appBackend.getTextWithDefault("clear_tm_confirm", "Click again to clear everything")
                                : appBackend.getTextWithDefault("lite_clear_cache_btn", "Clear")
                            Timer { id: clearTmDisarm; interval: 4000; onTriggered: clearTmButton.armed = false }
                            onClicked: {
                                if (!armed) { armed = true; clearTmDisarm.restart(); return }
                                armed = false; clearTmDisarm.stop()
                                if (appBackend.clearTranslationCache()) showToast(appBackend.getTextWithDefault("cache_cleared_toast", "Earlier translations were cleared."), "success")
                            }
                        }
                    }
                    SettingRow {
                        line: false
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_title", "Reset the program")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_desc", "Deletes all settings, API keys, the glossary and earlier translations. Your games are not touched.")
                        QuietButton {
                            danger: true
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_btn", "Reset")
                            onClicked: factoryResetDialog.open()
                        }
                    }
                }

                // ── Translation service ──────────────────────────────────
                ColumnLayout {
                    visible: pageSettings.settingsSubTab === 1
                    Layout.fillWidth: true
                    spacing: 14

                    SettingRow {
                        line: !serviceFields.visible
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_engine", "Translation service")
                        RlCombo {
                            objectName: "settingsServiceCombo"
                            Layout.preferredWidth: 280
                            enabled: !isTranslating
                            model: appBackend.uiTrigger, appBackend.engineList
                            textRole: "name"; valueRole: "id"
                            value: appBackend.selectedEngine || "google"
                            onActivated: { appBackend.setSelectedEngine(currentValue); appBackend.refreshUI() }
                        }
                    }
                    ServiceFields {
                        id: serviceFields
                        visible: needed
                        full: true; advanced: pageSettings.advanced
                        Layout.fillWidth: true
                    }

                    // A profile for one family of models that only translate
                    SettingRow {
                        visible: pageSettings.hyMtRow
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("hy_mt2_title", "Tencent Hy-MT models")
                        hint: appBackend.uiTrigger, appBackend.hyMt2Active
                            ? appBackend.getTextWithDefault("hy_mt2_detected", "Recognized: the model's own instructions are used.") + " " + appBackend.getTextWithDefault("hy_mt2_single_note", "Each line is sent on its own.")
                            : appBackend.getTextWithDefault("hy_mt2_not_detected", "The model's name does not say Hy-MT.")
                        RlCombo {
                            Layout.preferredWidth: 220
                            visible: pageSettings.has("ai_model_profile")
                            textRole: "name"; valueRole: "id"
                            value: appBackend.aiModelProfile || "auto"
                            model: appBackend.uiTrigger, [
                                { "id": "auto", "name": appBackend.getTextWithDefault("hy_mt2_profile_auto", "Recognize by name") },
                                { "id": "hy_mt2", "name": appBackend.getTextWithDefault("hy_mt2_profile_force", "Always on") },
                                { "id": "generic", "name": appBackend.getTextWithDefault("hy_mt2_profile_off", "Off") }
                            ]
                            onActivated: appBackend.aiModelProfile = currentValue
                        }
                    }

                    // What the user wants to tell the model
                    SettingRow {
                        visible: appBackend.selectedEngineIsLlm
                        stacked: true
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_prompt_label", "Your own instructions for the AI")
                        hint: appBackend.uiTrigger, appBackend.hyMt2Active && appBackend.selectedEngine === "local_llm"
                            ? appBackend.getTextWithDefault("ai_prompt_ignored_hy_mt2", "Hy-MT models take no instructions: this text is not used while the Hy-MT profile is on.")
                            : appBackend.getTextWithDefault("ai_prompt_hint", "For example the tone of the game or how characters address each other. Can stay empty.")
                        RlTextArea {
                            Layout.fillWidth: true; implicitHeight: 96
                            value: appBackend.aiCustomSystemPrompt
                            onCommitted: (text) => appBackend.aiCustomSystemPrompt = text
                        }
                    }

                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("engine_fallback_title", "Use another service when this one fails")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("engine_fallback_desc", "Lines the chosen service cannot translate go to Google or Bing. Off: your text goes to the chosen service only.")
                        RlSwitch {
                            id: engineFallbackSwitch
                            objectName: "engineFallbackSwitch"
                            checked: appBackend.allowEngineFallback
                            enabled: !isTranslating
                            onToggled: appBackend.allowEngineFallback = checked
                            Connections {
                                target: appBackend
                                function onAllowEngineFallbackChanged() { engineFallbackSwitch.checked = appBackend.allowEngineFallback }
                            }
                        }
                    }
                    SettingRow {
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("lite_cache_title", "Reuse earlier translations")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("lite_cache_desc", "A sentence that was translated before is not sent again: faster, and free with paid services.")
                        RlSwitch { checked: appBackend.useCache; onToggled: appBackend.useCache = checked }
                    }

                    // How the AI is asked (developer settings)
                    Section {
                        visible: appBackend.selectedEngineIsLlm && pageSettings.advanced.some(function(name) { return name.indexOf("ai_") === 0 && name !== "ai_model_profile" })
                        text: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_tuning_title", "How the AI is asked")
                    }
                    ColumnLayout {
                        visible: appBackend.selectedEngineIsLlm
                        Layout.fillWidth: true
                        spacing: 14
                        SettingRow {
                            objectName: "aiBatchModeRow"
                            visible: pageSettings.batchFormats && pageSettings.has("ai_batch_format")
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_mode_label", "How lines are sent")
                            hint: {
                                appBackend.uiTrigger
                                if (appBackend.aiBatchFormat === "single") return appBackend.getTextWithDefault("ai_mode_single_desc", "Every line on its own, without the lines around it. For small local models.")
                                if (appBackend.aiBatchFormat === "json") return appBackend.getTextWithDefault("ai_mode_json_desc", "As a numbered list. Good for menus.")
                                if (appBackend.aiBatchFormat === "xml") return appBackend.getTextWithDefault("ai_mode_xml_desc", "In tags. For older models that fail with JSON.")
                                return appBackend.getTextWithDefault("ai_mode_scene_desc", "As a scene, so the AI knows who speaks to whom. The best choice for stories.")
                            }
                            RlCombo {
                                Layout.preferredWidth: 220
                                textRole: "name"; valueRole: "id"
                                value: appBackend.aiBatchFormat || "scene"
                                model: appBackend.uiTrigger, [
                                    { "id": "scene", "name": appBackend.getTextWithDefault("ai_mode_scene", "As a scene") },
                                    { "id": "json", "name": appBackend.getTextWithDefault("ai_mode_json", "As a list (JSON)") },
                                    { "id": "xml", "name": appBackend.getTextWithDefault("ai_mode_xml", "In tags (XML)") },
                                    { "id": "single", "name": appBackend.getTextWithDefault("ai_mode_single", "Line by line") }
                                ]
                                onActivated: appBackend.aiBatchFormat = currentValue
                            }
                        }
                        SliderRow {
                            setting: "ai_scene_batch_size"
                            visible: pageSettings.has(setting) && pageSettings.batchFormats && appBackend.aiBatchFormat === "scene"
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_scene_size_label", "Lines in one scene")
                            from: appBackend.aiSceneLinesMin; to: 50; stepSize: 5
                            value: Math.max(appBackend.aiSceneBatchSize, from)
                            onChanged: (v) => appBackend.aiSceneBatchSize = Math.round(v)
                        }
                        SliderRow {
                            setting: "ai_batch_size"
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_batch_label", "Lines in one request")
                            from: 1; to: 50; stepSize: 1; value: appBackend.aiBatchSize
                            onChanged: (v) => appBackend.aiBatchSize = v
                        }
                        SliderRow {
                            setting: "ai_concurrency"
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_concurrency_label", "Requests at the same time")
                            from: appBackend.aiConcurrencyMin; to: 10; stepSize: 1; value: Math.max(appBackend.aiConcurrency, from)
                            onChanged: (v) => appBackend.aiConcurrency = v
                        }
                        SliderRow {
                            setting: "ai_temperature"
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_temp_label", "Freedom (temperature)")
                            hint: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_temp_hint", "Low stays close to the original, high writes more freely.")
                            from: 0.0; to: 1.0; stepSize: 0.05; value: appBackend.aiTemperature
                            shown: current.toFixed(2)
                            onChanged: (v) => appBackend.aiTemperature = v
                        }
                        SliderRow {
                            setting: "ai_max_tokens"
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_tokens_label", "Longest answer (tokens)")
                            from: appBackend.aiMaxTokensMin; to: 8192; stepSize: 256; value: Math.max(appBackend.aiMaxTokens, from)
                            onChanged: (v) => appBackend.aiMaxTokens = v
                        }
                        SliderRow {
                            setting: "ai_timeout"
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_timeout_label", "Longest wait for an answer")
                            from: 10; to: 300; stepSize: 10; value: appBackend.aiTimeout
                            shown: Math.round(current) + " s"
                            onChanged: (v) => appBackend.aiTimeout = v
                        }
                        SliderRow {
                            setting: "ai_retry_count"
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("ai_retry_label", "Tries for a failed request")
                            from: 1; to: 5; stepSize: 1; value: appBackend.aiRetryCount
                            onChanged: (v) => appBackend.aiRetryCount = v
                        }
                    }
                    HiddenNote { visible: !appBackend.developerMode && (appBackend.selectedEngineIsLlm || appBackend.selectedEngine === "local_llm") }
                }

                // ── Games ────────────────────────────────────────────────
                ColumnLayout {
                    visible: pageSettings.settingsSubTab === 2
                    Layout.fillWidth: true
                    spacing: 18
                    Note { text: appBackend.uiTrigger, appBackend.getTextWithDefault("settings_section_game", "These apply to every game made with the chosen engine.") }
                    // The engine whose options are shown: the selected game's, until another is picked.
                    Flow {
                        visible: appBackend.game.engines.length > 1
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: appBackend.game.engines
                            QuietButton {
                                required property var modelData
                                selected: pageSettings.engineShown === modelData.type
                                text: modelData.label
                                onClicked: pageSettings.enginePicked = modelData.type
                            }
                        }
                    }
                    GameOptions {
                        objectName: "settingsGameOptions"
                        Layout.fillWidth: true
                        enabled: !isTranslating
                        gameType: pageSettings.engineShown
                        options: appBackend.developerMode, appBackend.game.settingsOptions(pageSettings.engineShown)
                    }
                    HiddenNote {}
                }

                // ── Connection ───────────────────────────────────────────
                ColumnLayout {
                    visible: pageSettings.settingsSubTab === 3
                    Layout.fillWidth: true
                    spacing: 14

                    SettingRow {
                        objectName: "cardProxySettings"
                        line: !appBackend.proxy.proxyEnabled
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("group_proxy", "Use a proxy")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("proxy_card_desc", "Sends the texts through your own HTTP proxy, for example when a service is blocked where you are.")
                        RlSwitch { objectName: "proxyEnabledSwitch"; checked: appBackend.proxy.proxyEnabled; onToggled: appBackend.proxy.proxyEnabled = checked }
                    }
                    ColumnLayout {
                        visible: appBackend.proxy.proxyEnabled
                        Layout.fillWidth: true
                        spacing: 14
                        SettingRow {
                            stacked: true; line: false
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("proxy_url_label", "Proxy address")
                            RlField {
                                id: proxyUrlField
                                Layout.fillWidth: true
                                hint: appBackend.uiTrigger, appBackend.getTextWithDefault("proxy_url_placeholder", "http://user:pass@host:port")
                                value: appBackend.proxy.proxyUrl
                                onEditingFinished: appBackend.proxy.proxyUrl = text
                            }
                        }
                        SettingRow {
                            stacked: true; line: false
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("manual_proxies_note", "More addresses, one per line (host:port)")
                            RlTextArea {
                                id: proxyListArea
                                Layout.fillWidth: true; implicitHeight: 84
                                wrap: false
                                value: appBackend.proxy.proxyList
                                onCommitted: (text) => appBackend.proxy.proxyList = text
                            }
                        }
                        SettingRow {
                            visible: proxyListArea.text.trim().length > 0
                            line: false
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("auto_rotate_label", "Take turns")
                            hint: appBackend.uiTrigger, appBackend.getTextWithDefault("auto_rotate_tooltip", "Each request goes through the next address.")
                            RlSwitch { checked: appBackend.proxy.proxyAutoRotate; onToggled: appBackend.proxy.proxyAutoRotate = checked }
                        }
                        Note {
                            visible: appBackend.proxy.proxyIgnoredCount > 0
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("proxy_ignored_entries", "{count} address(es) cannot be used (SOCKS or wrong format) and are skipped.").replace("{count}", appBackend.proxy.proxyIgnoredCount)
                            color: Theme.warn
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 12
                            QuietButton {
                                objectName: "proxyTestButton"
                                enabled: !appBackend.proxy.proxyTesting
                                glyph: Icons.refreshCw
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("refresh_proxies_btn", "Test the connection")
                                onClicked: {
                                    appBackend.proxy.proxyUrl = proxyUrlField.text
                                    appBackend.proxy.proxyList = proxyListArea.text
                                    appBackend.proxy.testProxies()
                                }
                            }
                            Label {
                                objectName: "proxyTestResultLabel"
                                Layout.fillWidth: true; wrapMode: Text.WordWrap; font.pixelSize: 12
                                text: appBackend.proxy.proxyTesting ? (appBackend.uiTrigger, appBackend.getTextWithDefault("proxy_refreshing", "Testing...")) : appBackend.proxy.proxyTestResult
                                color: appBackend.proxy.proxyTesting ? Theme.txt2 : (appBackend.proxy.proxyTestOk ? Theme.success : Theme.error)
                            }
                        }
                        Note { text: appBackend.uiTrigger, appBackend.getTextWithDefault("proxy_scope_note", "Used by Google, Bing, NVIDIA, DeepL, OpenAI, DeepSeek and Gemini. Local models never go through the proxy. SOCKS proxies are not supported.") }
                    }

                    Section {
                        visible: ["max_concurrent_threads", "request_delay", "max_batch_size", "use_multi_endpoint", "enable_parallel_batch"].some(pageSettings.has)
                        text: appBackend.uiTrigger, appBackend.getTextWithDefault("settings_section_perf", "Speed")
                    }
                    SliderRow {
                        setting: "max_concurrent_threads"
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("concurrency_label", "Requests at the same time")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("concurrency_hint", "More is faster, but a service may refuse you for a while.")
                        from: 1; to: 32; stepSize: 1; value: appBackend.maxConcurrentThreads
                        onChanged: (v) => appBackend.maxConcurrentThreads = v
                    }
                    SliderRow {
                        setting: "request_delay"
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("delay_label", "Pause between requests")
                        from: 0.0; to: 3.0; stepSize: 0.05; value: appBackend.requestDelay
                        shown: current.toFixed(2) + " s"
                        onChanged: (v) => appBackend.requestDelay = v
                    }
                    SliderRow {
                        setting: "max_batch_size"
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("batch_label", "Lines in one request")
                        from: 10; to: 500; stepSize: 10; value: appBackend.maxBatchSize
                        onChanged: (v) => appBackend.maxBatchSize = v
                    }
                    SettingRow {
                        visible: pageSettings.has("use_multi_endpoint")
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("multi_endpoint_title", "Use several Google servers")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("multi_endpoint_desc", "Spreads the requests so that Google refuses fewer of them.")
                        RlSwitch { checked: appBackend.useMultiEndpoint; onToggled: appBackend.useMultiEndpoint = checked }
                    }
                    SettingRow {
                        visible: pageSettings.has("enable_parallel_batch")
                        title: appBackend.uiTrigger, appBackend.getTextWithDefault("parallel_batch_label", "Send requests side by side")
                        hint: appBackend.uiTrigger, appBackend.getTextWithDefault("parallel_batch_desc", "Much faster. Turn it off when the service refuses requests.")
                        RlSwitch { checked: appBackend.enableParallelBatch; onToggled: appBackend.enableParallelBatch = checked }
                    }
                    HiddenNote {}
                }
            }
            // Marks the switch when the note on the Translate page led here
            Rectangle {
                id: developerMark
                z: -1
                visible: opacity > 0 && pageSettings.settingsSubTab === 0
                opacity: 0
                x: tabs.x - 12; width: tabs.width + 24
                y: tabs.y + developerRow.y - 10; height: developerRow.height + 10
                radius: 8; color: Theme.selected
                SequentialAnimation {
                    id: developerFlash
                    NumberAnimation { target: developerMark; property: "opacity"; to: 1; duration: 150 }
                    PauseAnimation { duration: 1400 }
                    NumberAnimation { target: developerMark; property: "opacity"; to: 0; duration: 500 }
                }
            }
        }
    }
}
