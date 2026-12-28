// What the selected translation service needs: key, model, address. Shown on the
// Translate page, and on the Settings page with full: true (everything there is).
// Names that are not defined in this file (ggufDialog, llamaServerDialog) belong
// to Main.qml.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ColumnLayout {
    id: fields
    property bool full: false
    property var advanced: []        // names of the advanced settings to show
    readonly property string service: appBackend.selectedEngine
    readonly property bool openaiLike: service === "openai" || service === "deepseek" || service === "openrouter"
    readonly property bool builtin: appBackend.localLlmMode === "builtin"
    // Google and Bing need nothing
    readonly property bool needed: openaiLike || ["deepl", "nvidia", "gemini", "local_llm", "libretranslate", "custom"].indexOf(service) >= 0
                                   || appBackend.selectedEngineShowsApiNote
    // The service cannot work before the user fills something in
    readonly property bool missing: service === "deepl" ? !appBackend.deeplApiKey
        : service === "nvidia" ? !appBackend.nvidiaApiKey
        : service === "gemini" ? !appBackend.geminiApiKey
        : openaiLike ? !appBackend.openaiApiKey && !appBackend.openaiBaseUrl
        : service === "local_llm" && builtin ? !appBackend.localLlmGgufPath : false
    function has(name) { return fields.full && fields.advanced.indexOf(name) >= 0 }

    spacing: 14

    // A name above its control; two of them share a line when there is room
    component Named: ColumnLayout {
        property string name: ""
        Layout.fillWidth: true; Layout.preferredWidth: 1
        Layout.alignment: Qt.AlignTop
        spacing: 6
        Label { Layout.fillWidth: true; text: parent.name; color: Theme.txt; font.pixelSize: 14; elide: Text.ElideRight }
    }
    component Pair: GridLayout {
        Layout.fillWidth: true
        columns: fields.width >= 440 ? 2 : 1
        columnSpacing: 14; rowSpacing: 12
    }
    component Note: Label {
        Layout.fillWidth: true
        color: Theme.txt2; font.pixelSize: 12; wrapMode: Text.WordWrap
    }

    // ── Web services with a key ──────────────────────────────────────────
    Named {
        visible: fields.service === "deepl"
        name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_deepl_key", "DeepL API key")
        RlField {
            objectName: fields.full ? "settingsDeeplKeyField" : "quickDeeplKeyField"
            Layout.fillWidth: true; secret: true
            value: appBackend.deeplApiKey
            onEditingFinished: appBackend.deeplApiKey = text
        }
    }

    Pair {
        visible: fields.service === "nvidia"
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_nvidia_key", "NVIDIA API key")
            RlField {
                Layout.fillWidth: true; secret: true; hint: "nvapi-..."
                value: appBackend.nvidiaApiKey
                onEditingFinished: appBackend.nvidiaApiKey = text
            }
            QuietButton {
                link: true; size: 12
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("link_nvidia_get_key", "Get a free key")
                onClicked: Qt.openUrlExternally("https://build.nvidia.com/nvidia/riva-translate-4b-instruct-v2")
            }
        }
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_gemini_model", "Model")
            RlField {
                Layout.fillWidth: true; hint: "nvidia/riva-translate-4b-instruct-v2"
                value: appBackend.nvidiaModel
                onEditingFinished: appBackend.nvidiaModel = text
            }
        }
    }

    Pair {
        visible: fields.service === "gemini"
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_gemini_key", "Gemini API key")
            RlField {
                Layout.fillWidth: true; secret: true; hint: "AIza..."
                value: appBackend.geminiApiKey
                onEditingFinished: appBackend.geminiApiKey = text
            }
        }
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_gemini_model", "Model")
            RlField {
                Layout.fillWidth: true; hint: "gemini-2.0-flash"
                value: appBackend.geminiModel
                onEditingFinished: appBackend.geminiModel = text
            }
        }
        Named {
            Layout.columnSpan: parent.columns
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_gemini_safety", "Safety filter")
            RlCombo {
                objectName: "geminiSafetyCombo"
                Layout.fillWidth: true
                textRole: "name"; valueRole: "id"
                value: appBackend.geminiSafetySettings || "BLOCK_NONE"
                model: appBackend.uiTrigger, [
                    { "id": "BLOCK_NONE", "name": appBackend.getTextWithDefault("gemini_safety_block_none", "Off: also translates adult scenes (recommended)") },
                    { "id": "BLOCK_ONLY_HIGH", "name": appBackend.getTextWithDefault("gemini_safety_only_high", "Only the most serious content") },
                    { "id": "STANDARD", "name": appBackend.getTextWithDefault("gemini_safety_standard", "Google's default (strict)") }
                ]
                onActivated: appBackend.geminiSafetySettings = currentValue
            }
        }
    }

    Pair {
        visible: fields.openaiLike
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_openai_key", "API key")
            RlField {
                Layout.fillWidth: true; secret: true; hint: "sk-..."
                value: appBackend.openaiApiKey
                onEditingFinished: appBackend.openaiApiKey = text
            }
        }
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_openai_model", "Model")
            RlField {
                Layout.fillWidth: true
                hint: fields.service === "openrouter" ? "deepseek/deepseek-v4.1-flash-1017" : fields.service === "deepseek" ? "deepseek-v4-flash" : "gpt-4o-mini"
                value: appBackend.openaiModel
                onEditingFinished: appBackend.openaiModel = text
            }
        }
        Named {
            objectName: fields.full ? "openaiBaseUrlRow" : ""
            visible: fields.full && fields.service === "openai"
            Layout.columnSpan: parent.columns
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("openai_base_url_label", "Server address (optional)")
            RlField {
                Layout.fillWidth: true; hint: "https://api.openai.com/v1"
                value: appBackend.openaiBaseUrl
                onEditingFinished: appBackend.openaiBaseUrl = text
            }
        }
    }

    Note {
        visible: appBackend.selectedEngineShowsApiNote
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("api_quality_note", "Short one-word lines, names and texts with many codes are sometimes kept as they are. You can change them on the Texts page after the run.")
    }

    // ── A model on this computer ─────────────────────────────────────────
    Named {
        objectName: fields.full ? "localLlmModeRow" : ""
        visible: fields.service === "local_llm"
        name: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_mode_label", "Where the model runs")
        RlCombo {
            Layout.fillWidth: true
            textRole: "name"; valueRole: "id"
            value: appBackend.localLlmMode || "external"
            model: appBackend.uiTrigger, [
                { "id": "external", "name": appBackend.getTextWithDefault("local_llm_mode_external", "In another program (Ollama, LM Studio)") },
                { "id": "builtin", "name": appBackend.getTextWithDefault("local_llm_mode_builtin", "In RenLocalizer, from a .gguf file") }
            ]
            onActivated: appBackend.localLlmMode = currentValue
        }
    }
    Pair {
        visible: fields.service === "local_llm" && !fields.builtin
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_ollama_url", "Server address")
            RlField {
                Layout.fillWidth: true; hint: "http://localhost:11434/v1"
                value: appBackend.localLlmUrl
                onEditingFinished: appBackend.localLlmUrl = text
            }
        }
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("label_ollama_model", "Model name")
            RlField {
                Layout.fillWidth: true; hint: "qwen2.5-coder:7b-instruct"
                value: appBackend.localLlmModel
                onEditingFinished: appBackend.localLlmModel = text
            }
        }
    }
    Named {
        visible: fields.service === "local_llm" && fields.builtin
        name: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_gguf_label", "Model file (.gguf)")
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            RlField {
                Layout.fillWidth: true; hint: "C:/models/model-Q4_K_M.gguf"
                value: appBackend.localLlmGgufPath
                onEditingFinished: appBackend.localLlmGgufPath = text
            }
            QuietButton {
                glyph: Icons.folderOpen
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("browse_btn", "Browse")
                onClicked: ggufDialog.open()
            }
        }
    }
    Pair {
        visible: fields.full && fields.service === "local_llm" && fields.builtin
        Named {
            Layout.columnSpan: fields.has("local_llm_gpu_layers") || fields.has("local_llm_ctx_size") ? 1 : parent.columns
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_backend_label", "Runs on")
            RlCombo {
                Layout.fillWidth: true
                textRole: "name"; valueRole: "id"
                value: appBackend.localLlmBackend || "vulkan"
                model: appBackend.uiTrigger, [
                    { "id": "vulkan", "name": appBackend.getTextWithDefault("local_llm_backend_vulkan", "Any graphics card (Vulkan, ~30 MB, recommended)") },
                    { "id": "cuda", "name": appBackend.getTextWithDefault("local_llm_backend_cuda", "NVIDIA card (CUDA, ~240 MB)") },
                    { "id": "cpu", "name": appBackend.getTextWithDefault("local_llm_backend_cpu", "Processor, no graphics card (~17 MB)") }
                ]
                onActivated: appBackend.localLlmBackend = currentValue
            }
        }
        Named {
            visible: fields.has("local_llm_gpu_layers")
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_gpu_layers_label", "GPU layers") + ": "
                + (layers.value < 0 ? appBackend.getTextWithDefault("local_llm_gpu_layers_auto", "All") : Math.round(layers.value))
            RlSlider {
                id: layers
                Layout.fillWidth: true
                from: -1; to: 99; stepSize: 1
                value: appBackend.localLlmGpuLayers
                onMoved: appBackend.localLlmGpuLayers = Math.round(value)
            }
        }
        Named {
            visible: fields.has("local_llm_ctx_size")
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_ctx_label", "Context (tokens)") + ": " + Math.round(context.value)
            RlSlider {
                id: context
                Layout.fillWidth: true
                from: 512; to: 32768; stepSize: 512
                value: appBackend.localLlmCtxSize
                onMoved: appBackend.localLlmCtxSize = Math.round(value)
            }
        }
    }
    Named {
        visible: fields.service === "local_llm" && fields.builtin && fields.has("local_llm_server_path")
        name: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_server_path_label", "Your own llama-server file (optional)")
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            RlField {
                Layout.fillWidth: true
                hint: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_server_path_hint", "Left empty, the downloaded one is used")
                value: appBackend.localLlmServerPath
                onEditingFinished: appBackend.localLlmServerPath = text
            }
            QuietButton {
                glyph: Icons.folderOpen
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("browse_btn", "Browse")
                onClicked: llamaServerDialog.open()
            }
        }
    }
    RowLayout {
        id: serverRow
        visible: fields.service === "local_llm" && fields.builtin
        readonly property string state_: appBackend.localServerStatus
        Layout.fillWidth: true; spacing: 10
        Rectangle {
            implicitWidth: 8; implicitHeight: 8; radius: 4
            color: serverRow.state_ === "ready" ? Theme.success : serverRow.state_ === "error" ? Theme.error
                 : serverRow.state_ === "stopped" ? Theme.txtDim : Theme.warn
        }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap; font.pixelSize: 12
            color: serverRow.state_ === "error" ? Theme.error : Theme.txt2
            text: {
                appBackend.uiTrigger
                var st = serverRow.state_
                var label = st === "ready" ? appBackend.getTextWithDefault("local_server_ready", "Running")
                    : st === "starting" ? appBackend.getTextWithDefault("local_server_starting", "Loading the model...")
                    : st === "downloading" ? appBackend.getTextWithDefault("local_server_downloading", "Downloading...")
                    : st === "error" ? appBackend.getTextWithDefault("local_server_error", "Error")
                    : fields.full ? appBackend.getTextWithDefault("local_server_stopped", "Stopped")
                    : appBackend.getTextWithDefault("local_llm_server_auto_start", "Starts by itself with the translation")
                return appBackend.localServerDetail ? label + ": " + appBackend.localServerDetail : label
            }
        }
        QuietButton {
            visible: fields.full && !appBackend.localRuntimeReady
            enabled: serverRow.state_ !== "downloading"
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("local_server_download_btn", "Download the runtime")
            onClicked: appBackend.downloadLocalRuntime()
        }
        QuietButton {
            visible: fields.full
            enabled: serverRow.state_ !== "starting" && serverRow.state_ !== "downloading"
            text: appBackend.uiTrigger, serverRow.state_ === "ready" ? appBackend.getTextWithDefault("local_server_stop_btn", "Stop")
                                                                     : appBackend.getTextWithDefault("local_server_start_btn", "Start")
            onClicked: serverRow.state_ === "ready" ? appBackend.stopLocalServer() : appBackend.startLocalServer()
        }
    }
    Note {
        visible: fields.full && fields.service === "local_llm" && fields.builtin
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_builtin_note", "The runtime is downloaded from the official llama.cpp release only when you ask, and checked before use. The model itself is not downloaded: choose your own .gguf file.")
    }
    Note {
        visible: fields.full && fields.service === "local_llm" && fields.builtin
        textFormat: Text.StyledText
        linkColor: Theme.txt
        onLinkActivated: (link) => Qt.openUrlExternally(link)
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("local_llm_credit", "Powered by <a href=\"https://github.com/ggml-org/llama.cpp\">llama.cpp</a> (MIT).")
    }
    Note {
        visible: fields.service === "local_llm" && fields.full
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("tip_local_llm_model_recommendation", "Small models (under 3B) often break the codes in game texts. Use at least a 7B or 8B model.")
    }

    // ── Your own server ──────────────────────────────────────────────────
    Pair {
        visible: fields.service === "libretranslate"
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("libretranslate_url_label", "LibreTranslate address")
            RlField {
                Layout.fillWidth: true; hint: "http://localhost:5000"
                value: appBackend.libretranslateUrl
                onEditingFinished: appBackend.libretranslateUrl = text
            }
        }
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("libretranslate_api_key_label", "LibreTranslate API key (optional)")
            RlField {
                Layout.fillWidth: true; secret: true
                value: appBackend.libretranslateApiKey
                onEditingFinished: appBackend.libretranslateApiKey = text
            }
        }
    }
    Pair {
        visible: fields.service === "custom"
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("custom_url_label", "Address of your service")
            RlField {
                Layout.fillWidth: true; hint: "http://localhost:8000/translate"
                value: appBackend.customEndpointUrl
                onEditingFinished: appBackend.customEndpointUrl = text
            }
        }
        Named {
            name: appBackend.uiTrigger, appBackend.getTextWithDefault("custom_api_key_label", "Its API key (optional)")
            RlField {
                Layout.fillWidth: true; secret: true
                value: appBackend.customEndpointApiKey
                onEditingFinished: appBackend.customEndpointApiKey = text
            }
        }
    }
}
