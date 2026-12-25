# AI model pricing calculator

A Claude skill that tells you what a marketing task costs on GPT, Claude, Gemini, Grok, Mistral, DeepSeek and other models. Prices come live from OpenRouter, so you don't need an API key.

![Cost of a 1,000-word article on six AI models](assets/calculator.png)

No Claude? Use the [AI API pricing calculator](https://0iq.marketing/data/ai-model-prices/) in your browser.

## Install

```
npx skills add mmweb3/ai-model-pricing-calculator
```

Or clone it into your skills folder:

```
git clone https://github.com/mmweb3/ai-model-pricing-calculator ~/.claude/skills/ai-model-pricing-calculator
```

## Ask Claude

> How much will 200 product descriptions cost on Claude and GPT?

Claude assumes 300 input and 250 output tokens for each description and answers with a table. At the prices of 25 December 2026:

| Model | One run | All runs | Input / 1M | Output / 1M |
|---|---:|---:|---:|---:|
| Claude Sonnet 5.6 | less than $0.01 | $0.62 | $2 | $10 |
| GPT-6.3 Astra | $0.01 | $2.48 | $8 | $40 |

## Use it without Claude

You need Python 3.9 or newer and nothing else.

```
python3 scripts/calc.py --task article --runs 100
python3 scripts/calc.py --input 300 --output 250 --runs 200 --models "claude,gpt"
python3 scripts/calc.py --words --input 1500 --output 1000 --runs 600 --json
```

| Task | Input tokens | Output tokens | Runs |
|---|---:|---:|---:|
| `article`: write a 1,000-word article | 2,000 | 1,500 | 20 |
| `meta`: write meta descriptions | 800 | 60 | 100 |
| `product`: rewrite a product page | 1,500 | 1,200 | 20 |
| `answers`: check AI answers | 300 | 700 | 300 |

These sizes are our estimates. Pass your own numbers to replace them.

The formula: (input tokens × input price + output tokens × output price) / 1,000,000 × runs.

## FAQ

**Where do the prices come from?**
From the public [OpenRouter models API](https://openrouter.ai/api/v1/models), at the moment you ask. If your network blocks it, the script uses the copy in `data/prices.json` and prints its date. A GitHub Action refreshes that copy every day.

**Which models does it compare by default?**
The newest general model of OpenAI, Anthropic, Google, xAI, Mistral and DeepSeek. Name others with `--models`.

**Is this what I'll pay in the ChatGPT or Claude app?**
No. These are API prices. The apps have their own subscription plans.

**What isn't included?**
Reasoning tokens, web search and other tool fees. They can add to the bill.

**How many tokens is a word?**
We count 1,000 English words as 1,300 tokens. Other languages usually need more.

## Tests

```
python3 -m unittest discover tests
```

## More from 0iq Marketing

[0iq Marketing](https://0iq.marketing/) helps companies get named in AI answers. Another free skill from us, [web3-aeo-checker](https://github.com/mmweb3/web3-aeo-checker), checks whether AI assistants can find and cite your site.

MIT license.
