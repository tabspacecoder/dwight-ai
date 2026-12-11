"""Build questions_40.json from (question, expected answer, episode id, scene index)."""
import json
from pathlib import Path

HERE = Path(__file__).parent
Q = [
 ("Where did your tux come from?", "grandfather; he was buried in it", "02-22", 1),
 ("Why do you never smile?", "showing teeth is a submission signal in primates", "02-21", 33),
 ("What do you have the best of in north eastern Pennsylvania?", "survival stock shelter", "07-17", 0),
 ("What instrument was Pam asking you to play at the bird's funeral?", "recorder", "03-04", 27),
 ("Why did you tip your urologist?", "cannot pulverize own kidney stones", "02-19", 20),
 ("Which movie did you compare training Ryan to?", "Training Day", "03-05", 47),
 ("Who are you and Michael like, in terms of your special connection?", "Batman and Robin, or Lone Ranger and Tonto", "02-04", 10),
 ("What have you brought into the office every day for eight years?", "pepper spray", "03-18", 1),
 ("Why did you stop shaving?", "girlfriend broke up with him", "04-03", 74),
 ("What character does your grandfather's Christmas costume represent, the one you were born to be?", "belsnickel", "09-09", 22),
 ("What is your dream vacation?", "sleep in, putter around farm, fish, run, check traps, go to empty office", "05-01", 102),
 ("When Jim has a good hand at poker, what is his tell?", "he coughs", "02-22", 35),
 ("What game did you play with Phillip, and what did he choose?", "Schrute or Consequences; the beet", "09-22", 50),
 ("What did you resign from after helping Michael pass his drug test?", "volunteer sheriff's deputy", "02-20", 35),
 ("What did you sign up for because your life was so great you wanted another one?", "Second Life", "04-05", 7),
 ("What was the one difference in your Second Life?", "he could fly", "04-05", 7),
 ("What do you hate most among all vermin?", "lice", "09-10", 16),
 ("What is your family tradition involving wild oats?", "a man who has sex with another woman gets a bag of oats on his doorstep from parents", "04-04", 18),
 ("What colour belt did your Sensei Ira promote you to?", "purple", "02-06", 2),
 ("What is your Sensei's name?", "Ira", "02-06", 2),
 ("How many acres is the beet farm your grandfather left you?", "60", "02-03", 14),
 ("Who do you run the beet farm with?", "cousin Mose", "02-03", 14),
 ("How many horses do you have?", "nine and three quarters", "06-04", 42),
 ("How many times a week do you do Krav Maga?", "four", "08-01", 7),
 ("What did you find at Jim and Pam's house while looking for the iPod?", "mold", "06-16", 42),
 ("What was your grandmother's ring made from?", "a bullet taken from her buttock", "09-22", 9),
 ("What did your aunt Shirley's death make you dress according to?", "Schrute codes of mourning", "09-17", 1),
 ("What is the one thing you say is a greater human weakness than nostalgia?", "the neck", "09-17", 25),
 ("How many home runs did you once hit against Little Flower Catholic?", "three", "05-25", 51),
 ("What prize do people get for finding your hidden deck of cards?", "a free soft drink", "03-11", 58),
 ("Which cousin of yours lives in Ohio?", "Amel", "05-25", 53),
 ("What natural fear does Mose have that would make him a good paper salesman?", "fear of paper", "09-13", 21),
 ("What event did you win by choosing yourself after a three way tie?", "Hay King", "07-09", 31),
 ("What did you see everywhere in Los Angeles while being kicked off the NCIS lot?", "food trucks", "08-13", 9),
 ("What business did you once start by putting an ad in the paper?", "escort service", "06-16", 25),
 ("What does Angela say she wants from you in exchange if you will not pay the thirty thousand dollars?", "intercourse to completion five times", "06-23", 23),
 ("What did you say about the school you attended to harness your mutant abilities?", "it was a conman copying Xavier's school from X-Men", "09-13", 24),
 ("What is the name of the factory job Michael almost had?", "bottle capper", "03-02", 46),
 ("What did Josh get arrested for when he was in the Coast Guard?", "trespassing after breaking into the women's barracks", "03-02", 49),
 ("Why did you tell Michael you had to go to the dentist?", "an emergency crown", "03-03", 25),
]
(HERE / "questions_40.json").write_text(json.dumps(
    [dict(id=i, question=q, expected=a, episode_id=e, scene_index=s) for i, (q, a, e, s) in enumerate(Q, 1)], indent=2))
print(len(Q))
