![Services and settings][title-services]

## ![][icon-languages] Which service?

- **Free and instant:** Google Translate or Bing. Nothing to set up.
- **The best quality:** DeepSeek, Gemini or OpenAI. Needs an API key.
- **Offline and private:** Local LLM. Needs a model on your computer.

Change it under **Service and options** on the game's page, or in **Settings › Translation service**.

![The service list under the game][service-options.png]

## ![][icon-key] Use an AI service

1. Get an API key on the service's own site. Most of them charge by use.
2. Choose the service and paste the key.
3. If you like, tell the AI about the game, for example its tone or how characters address each other.

![The settings of an AI service: key, model and your own instructions][settings-ai.png]

**Use another service when this one fails** sends lines the chosen service cannot translate to Google or Bing. Turn it off and your text goes to the chosen service only.

## ![][icon-cpu] Models on your own computer

- **Built in:** choose your `.gguf` file; the program downloads llama.cpp (checked by SHA256) and runs it.
- **Ollama:** `http://localhost:11434/v1`
- **LM Studio:** `http://localhost:1234/v1`

Small translation models such as Hy-MT work best one line at a time; the program has a profile for them.

## ![][icon-settings] Settings

![The General settings page][settings-general.png]

- **General:** language of the program, appearance, updates, clean up.
- **Translation service:** service, key, model, your own instructions.
- **Games:** choices kept for every game of an engine.
- **Connection:** proxy.

### Developer settings

Technical settings are hidden until you turn on **Developer settings**: speed and request sizes, AI temperature, Ren'Py's output mode, what is read from Unity games and so on. A **Developer** page with reports appears too. A setting you had already changed stays visible.

### Too many requests (429)

The program waits and tries again by itself. If it keeps happening, choose another service, or turn on developer settings and lower **Requests at the same time**.

## ![][icon-list] All services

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

[title-services]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/title-services.svg
[icon-languages]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-languages.svg
[service-options.png]: https://raw.githubusercontent.com/Lord0fTurk/RenLocalizer/main/.github/assets/service-options.png
[icon-key]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-key.svg
[settings-ai.png]: https://raw.githubusercontent.com/Lord0fTurk/RenLocalizer/main/.github/assets/settings-ai.png
[icon-cpu]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-cpu.svg
[icon-settings]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-settings.svg
[settings-general.png]: https://raw.githubusercontent.com/Lord0fTurk/RenLocalizer/main/.github/assets/settings-general.png
[icon-list]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-list.svg
