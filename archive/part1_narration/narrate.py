"""Synthesize per-scene narration with Kokoro (male voice) and report durations."""
import sys, json
import soundfile as sf
from kokoro_onnx import Kokoro

VOICE = sys.argv[1] if len(sys.argv) > 1 else "am_michael"
SPEED = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0

LINES = {
 "cold_open": "At the summit of Mount Everest, nearly nine kilometres up, the rock is limestone from an ancient seabed, full of fossil sea creatures. So how did an ocean floor end up on top of the world?",
 "title": "This is the story of India's great journey. From Gondwana, to the Himalayas.",
 "pangaea": "About two hundred million years ago, almost all of Earth's land was joined in one supercontinent: Pangaea. Its northern half was Laurasia, and its southern half was Gondwana, with the Tethys Ocean between them. India sat deep in the south, wedged between Africa, Madagascar, Antarctica and Australia. And the name Gondwana itself comes from India. It means the land of the Gond people.",
 "evidence": "How do we know? Fossils of the same plants and animals appear on continents that are now oceans apart. Glossopteris, an ancient seed-bearing tree, is found in South America, Africa, India, Antarctica and Australia. The reptile Lystrosaurus turns up in Antarctica, India and South Africa. Clues like these led Alfred Wegener to propose continental drift, in 1912.",
 "breakup": "Around one hundred and eighty million years ago, Gondwana began to tear. Its eastern half, India, Madagascar, Antarctica and Australia, pulled away from Africa. By about one hundred and thirty million years ago, India and Madagascar were splitting from Antarctica and Australia. Plumes of hot rock rising from the mantle helped crack the crust, pouring out lavas like the Rajmahal Traps of eastern India.",
 "island": "Roughly eighty-eight million years ago, India broke away from Madagascar, and set off on its own. It became an island continent, carrying its own plants and animals northward across the open ocean. Even eighty million years ago, it was still around six thousand four hundred kilometres south of Asia.",
 "deccan": "Then, about sixty-six million years ago, India drifted over the Reunion hotspot, a plume of hot rock rising from deep inside the Earth. Enormous eruptions flooded western India with lava, building the Deccan Traps, at around the same time the dinosaurs died out. The Seychelles broke off India's western edge, and as India moved on, the plume left a trail of volcanic islands behind it.",
 "speed": "After that, India sped up dramatically, racing north at eighteen to twenty centimetres a year. That's about as fast as your hair grows, and several times faster than its old neighbours. Why so fast? A 2007 study found that India's plate is only about a hundred kilometres thick, roughly half the thickness of the others. A thinner keel means less drag.",
 "tethys": "Ahead of India lay the Neo-Tethys Ocean. Its seafloor slid down beneath Asia at a subduction zone, much like the Andes today, feeding a chain of volcanoes. And riding at India's front edge were thick layers of ancient seafloor sediment.",
 "collision": "Around fifty million years ago, India finally met Asia. Scientists still debate the exact date, anywhere from sixty to forty million years ago. But continental crust is too light to sink like seafloor. So instead, it crumpled, thickened, and piled up. The collision slowed India to about four to six centimetres a year. But it never stopped pushing.",
 "himalaya": "All that stacked crust built the Himalayas, and lifted the vast Tibetan Plateau behind them. Limestone that formed on a tropical seafloor about four hundred and fifty million years ago was carried all the way to the top. That's why fossils of sea creatures sit on the summit of Everest today.",
 "today": "And the collision isn't over. India still pushes into Asia by a few centimetres every year, and the Himalayas keep rising, millimetre by millimetre. That strain is released in earthquakes, like the 2015 Gorkha earthquake in Nepal. New research even suggests the Indian plate may be peeling apart, deep beneath Tibet.",
 "recap": "So, over two hundred million years, India split from Gondwana, crossed an ocean, rode over a volcanic hotspot, and crashed into Asia, raising the highest mountains on Earth.",
 "end": "The dates are approximate, and scientists are still refining this story.",
}

k = Kokoro("kokoro.onnx", "voices.bin")
out = {}
for name, text in LINES.items():
    samples, sr = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
    sf.write(f"vo_{name}.wav", samples, sr)
    out[name] = round(len(samples) / sr, 2)
    print(name, out[name], flush=True)
json.dump(out, open("durations.json", "w"))
