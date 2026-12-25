---
name: ai-model-pricing-calculator
description: Estimates what a marketing or content task costs on GPT, Claude, Gemini, Grok, Mistral, DeepSeek and other models through their APIs. Use when someone asks how much it costs to write articles, product descriptions or meta descriptions with AI, which model is cheapest for a job, how to compare LLM API prices, or what a prompt will cost at volume. Uses live OpenRouter prices, no API key.
license: MIT
---

# AI model pricing calculator

Answer with real numbers from `scripts/calc.py`. Never quote model prices from memory: they change often.

## Steps

1. Work out the task: input per run, output per run, number of runs. If the person named a common task, use `--task`:
   - `article`: write a 1,000-word article (2,000 input, 1,500 output tokens)
   - `meta`: write a meta description (800, 60)
   - `product`: rewrite a product page (1,500, 1,200)
   - `answers`: check AI answers (300, 700)
   Otherwise estimate from words: 1,000 English words is about 1,300 tokens. Say which sizes you assumed.
2. Run the script from this skill's folder. Add `--models` only if the person named models or companies.
   `python3 scripts/calc.py --task article --runs 100 --models "claude,gpt"`
3. Reply with the table, name the cheapest model, and give the date of the prices. If the script says the prices are a saved copy, tell the person they may be out of date.
4. Add one line on what is not included: reasoning tokens, web search and other tool fees. ChatGPT and Claude apps have their own subscription plans, so these prices do not apply there.

The cheapest model is not always the right one. If quality matters for the task, suggest trying two models on one real example first.

## Options

`--input N --output N` tokens per run, `--words` to give them in words, `--runs N`, `--models "a,b"`, `--offline` for the saved prices, `--json`.
A family name such as `claude` gives that company's newest model. A fuller name such as `sonnet 5.6` gives that model.

## Examples

**"How much will 200 product descriptions cost on Claude and GPT?"** A description is short, so assume 300 input and 250 output tokens:
`python3 scripts/calc.py --input 300 --output 250 --runs 200 --models "claude,gpt"`

**"What's the cheapest model for 50 blog posts a month?"**
`python3 scripts/calc.py --task article --runs 50`

**"I send 1,500 words and get 1,000 back, 20 times a day. Gemini or DeepSeek?"** 20 a day is about 600 a month:
`python3 scripts/calc.py --words --input 1500 --output 1000 --runs 600 --models "gemini,deepseek"`
