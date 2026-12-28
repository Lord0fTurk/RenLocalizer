# Translation services and settings

## Which service?

| You want | Use | You need |
| :--- | :--- | :--- |
| Free and instant | Google Translate or Bing | Nothing |
| The best quality | DeepSeek, Gemini or OpenAI | An API key |
| Offline and private | Local LLM | A model on your computer |

Change it under **Service and options** on the game's page, or in **Settings › Translation service**.

<p align="center"><img src="https://raw.githubusercontent.com/Lord0fTurk/RenLocalizer/main/.github/assets/service-options.png" width="640" alt="The service list under the game"></p>

## Use an AI service

1. Get an API key on the service's own site. Most of them charge by use.
2. Choose the service and paste the key.
3. If you like, tell the AI about the game, for example its tone or how characters address each other.

<p align="center"><img src="https://raw.githubusercontent.com/Lord0fTurk/RenLocalizer/main/.github/assets/settings-ai.png" width="720" alt="The settings of an AI service: key, model and your own instructions"></p>

**Use another service when this one fails** sends lines the chosen service cannot translate to Google or Bing. Turn it off and your text goes to the chosen service only.

<details>
<summary><b>All services</b></summary>
<br>

| Service | Needs | Notes |
| :--- | :--- | :--- |
| Google Translate | Nothing | The default. Several servers, falls back to Bing if all refuse. |
| Bing / Microsoft Edge | Nothing | Its own limits, separate from Google's. |
| DeepL | API key | Strong for European languages. |
| NVIDIA Riva | Free `nvapi-` key | A translation model, about 40 requests a minute. |
| DeepSeek | API key | Good quality for little money. |
| Google Gemini | API key | Free tier available. Content filter is adjustable. |
| OpenRouter | API key | Hundreds of models, named `vendor/model`. |
| OpenAI | API key | Also any OpenAI-compatible address. |
| Local LLM | `.gguf` file, Ollama or LM Studio | Nothing leaves your computer. |
| LibreTranslate, custom endpoint | Your own server | Self-hosted. |
</details>

## Models on your own computer

- **Built in:** choose your `.gguf` file; the program downloads llama.cpp (checked by SHA256) and runs it.
- **Ollama:** `http://localhost:11434/v1`
- **LM Studio:** `http://localhost:1234/v1`

Small translation models such as Hy-MT work best one line at a time; the program has a profile for them.

## Settings

<p align="center"><img src="https://raw.githubusercontent.com/Lord0fTurk/RenLocalizer/main/.github/assets/settings-general.png" width="720" alt="The General settings page"></p>

| Page | What is there |
| :--- | :--- |
| **General** | Language of the program (12), appearance, updates, clean up |
| **Translation service** | Service, key, model, your own instructions |
| **Games** | Choices kept for every game of an engine |
| **Connection** | Proxy |

### Developer settings

Technical settings are hidden until you turn on **Developer settings**: speed and request sizes, AI temperature, Ren'Py's output mode, what is read from Unity games and so on. A **Developer** page with reports appears too. A setting you had already changed stays visible.

### Too many requests (429)

The program waits and tries again by itself. If it keeps happening, choose another service, or turn on developer settings and lower **Requests at the same time**.
