Krillion is a trivia game that exploded in popularity recently, reaching about 6 million players every day. I built an AI agent that can navigate the website and play the game at a superhuman level. It has not lost once and reached 2043 elo, which for krillion is stratospherically high(the highest I can find on the internet was 2004)

It works by using playwright and LLM APIs. It begins by launching krillion in chrome and loading into a match, bypassing the captcha. Once in a 1v1 it extracts the question prompt and queries various LLMs available through Cerebras. 

The bot is so strong because it generates novel high quality answers in the fraction of a second(credit to Cerebras for their high quality services), types the answers instantly, and remembers answers previously said. Often times a very strong player can come to grips with the bot for hours on end, but in these situations the bot simply wins through stamina. After winning, it automatically loads into a new game.

The code is very straightforward to run. My friend who has no coding experience was able to get it to run on his machine without my assistance.

