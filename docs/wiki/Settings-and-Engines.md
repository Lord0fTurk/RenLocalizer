# Translation services and settings

## Which service?

| You want | Use | You need |
| :--- | :--- | :--- |
| Free and instant | Google Translate or Bing | Nothing |
| The best quality | DeepSeek, Gemini or OpenAI | An API key |
| Offline and private | Local LLM | A model on your computer |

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

**Use another service when this one fails** (on by default) sends lines the chosen service cannot translate to Google or Bing. Turn it off and your text goes to the chosen service only.

## Local models

- **Built in:** choose your `.gguf` file; the program downloads llama.cpp (checked by SHA256) and runs it.
- **Ollama:** `http://localhost:11434/v1`
- **LM Studio:** `http://localhost:1234/v1`

Small translation models such as Hy-MT work best one line at a time; the program has a profile for them. Models with strong content filters may refuse adult games.

## Settings pages

| Page | What is there |
| :--- | :--- |
| **General** | Program language (12), dark or light, accent colour, notifications, developer settings, updates, forgetting earlier translations, reset |
| **Translation service** | Keys, models and your own instructions for the AI |
| **Games** | Choices kept for every game of an engine |
| **Connection** | Proxy |

### Developer settings

Technical settings are hidden until you turn on **Developer settings**: speed and request sizes, AI temperature and timeouts, Ren'Py's output mode, what Unity reads, and so on. It also adds a **Developer** page with reports. A setting you had already changed stays visible.

### Too many requests (429)

The program waits and tries again by itself. If it keeps happening, turn on developer settings and lower **Requests at the same time**, or raise **Pause between requests**, or choose another service.
