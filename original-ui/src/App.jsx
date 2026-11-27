import heartStringsLogo from "./assets/heartstrings-new-logo-icon-full.png";
import React, { useEffect, useMemo, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

const slides = [
  {
    image: "https://images.unsplash.com/photo-1511895426328-dc8714191300?auto=format&fit=crop&w=1600&q=80",
  },
  {
    image: "https://images.unsplash.com/photo-1529156069898-49953e39b3ac?auto=format&fit=crop&w=1600&q=80",
  },
  {
    image: "https://images.unsplash.com/photo-1529333166437-7750a6dd5a70?auto=format&fit=crop&w=1600&q=80",
  },
];

const previewSteps = [
  {
    label: "Photos",
    title: "A Life in Pictures",
    subtitle: "Old photographs, family moments, birthdays, quiet smiles, and the pictures that still make everyone pause.",
    type: "photos",
  },
  {
    label: "Profile",
    title: "Aanya Meera Shah",
    subtitle: "1958 – 2024 · Mother, teacher, storyteller, and the heart of every room.",
    type: "profile",
  },
  {
    label: "Timeline",
    title: "Her Beautiful Journey",
    subtitle: "A gentle timeline of childhood, family, milestones, favorite places, and the chapters that shaped her life.",
    type: "timeline",
  },
  {
    label: "Memories",
    title: "Moments We Still Smile About",
    subtitle: "Sunday chai, old songs in the kitchen, and the way she remembered everyone’s favorite sweet.",
    type: "memories",
  },
  {
    label: "Tributes",
    title: "Words from Loved Ones",
    subtitle: "Small notes from family and friends, gathered gently in one place.",
    type: "tributes",
  },
  {
    label: "Voice",
    title: "A Voice to Hold Onto",
    subtitle: "A short audio memory, blessing, or favorite story preserved for the people who miss them most.",
    type: "voice",
  },
  {
    label: "Letters",
    title: "Letters to Their Heart",
    subtitle: "Private messages family members can write whenever they want to feel close again.",
    type: "letters",
  },
  {
    label: "Family",
    title: "The People They Loved",
    subtitle: "A simple family tree showing generations, relationships, and the people connected by love.",
    type: "tree",
  },
  {
    label: "Traditions",
    title: "Things That Made Them, Them",
    subtitle: "Favorite recipes, songs, sayings, prayers, holidays, and the little traditions the family never wants to lose.",
    type: "traditions",
  },
];

const Button = ({ children, dark = true, className = "", ...props }) => (
  <button
    className={`rounded-full px-6 py-3 text-sm font-medium transition-all ${
      dark
        ? "bg-[#7f4f45] text-white hover:bg-[#6d4038] shadow-lg shadow-rose-900/10"
        : "bg-white/80 text-[#6f463e] ring-1 ring-rose-200 hover:bg-white"
    } ${className}`}
    {...props}
  >
    {children}
  </button>
);

const HeartStringsLogo = ({ className = "" }) => (
  <img
    src={heartStringsLogo}
    alt="HeartStrings logo"
    className={`h-[60px] w-auto shrink-0 object-contain drop-shadow-[0_2px_8px_rgba(0,0,0,0.18)] md:h-[60px] ${className}`}
  />
);

const CircleIcon = ({ children, dark = false }) => (
  <span
    className={`inline-flex h-9 w-9 items-center justify-center rounded-full text-sm font-semibold ${
      dark ? "bg-[#7f4f45] text-white" : "bg-[#fff6f0] text-[#7f4f45]"
    }`}
  >
    {children}
  </span>
);

const QRMark = () => (
  <div className="grid h-10 w-10 grid-cols-3 gap-1 rounded-lg bg-[#fff6f0] p-1">
    {Array.from({ length: 9 }).map((_, i) => (
      <span key={i} className={`${[0, 2, 4, 6, 8].includes(i) ? "bg-[#7f4f45]" : "bg-[#e8cfc3]"} rounded-sm`} />
    ))}
  </div>
);

const FadeSection = ({ children, className = "", ...props }) => (
  <motion.section
    initial={{ opacity: 0, y: 56 }}
    whileInView={{ opacity: 1, y: 0 }}
    viewport={{ once: false, amount: 0.2 }}
    transition={{ duration: 1.05, ease: "easeOut" }}
    className={className}
    {...props}
  >
    {children}
  </motion.section>
);

const LegacyPreview = () => {
  const [step, setStep] = useState(0);
  const active = previewSteps[step];

  useEffect(() => {
    const timer = setInterval(() => setStep((current) => (current + 1) % previewSteps.length), 3300);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="rounded-[2.5rem] border border-[#efd9cf] bg-white/70 p-4 shadow-2xl shadow-rose-900/10 backdrop-blur">
      <div className="rounded-[2rem] bg-[#fffdfb] p-4 text-[#3b2924]">
        <div className="flex items-center justify-between border-b border-[#f1ded5] pb-4">
          <div>
            <p className="text-xs uppercase tracking-[0.22em] text-[#a87b6d]">StoryThread Preview</p>
            <div className="font-semibold">A living thread of memories</div>
          </div>
          <QRMark />
        </div>

        <div className="relative mt-5 min-h-[450px] overflow-hidden rounded-[1.5rem] bg-gradient-to-br from-[#fff7f1] via-[#fffaf7] to-[#f5e4da] p-5">
          <AnimatePresence mode="wait">
            <motion.div
              key={active.type}
              initial={{ opacity: 0, y: 26 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -26 }}
              transition={{ duration: 0.75, ease: "easeOut" }}
              className="absolute inset-0 p-5"
            >
              {active.type === "photos" && (
                <div>
                  <h3 className="mb-4 text-2xl font-semibold">{active.title}</h3>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="h-40 rounded-3xl bg-cover bg-center grayscale-[25%]" style={{ backgroundImage: "url('https://images.unsplash.com/photo-1511895426328-dc8714191300?auto=format&fit=crop&w=900&q=80')" }} />
                    <div className="h-40 rounded-3xl bg-cover bg-center" style={{ backgroundImage: "url('https://images.unsplash.com/photo-1529156069898-49953e39b3ac?auto=format&fit=crop&w=900&q=80')" }} />
                    <div className="col-span-2 h-32 rounded-3xl bg-cover bg-center grayscale" style={{ backgroundImage: "url('https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=900&q=80')" }} />
                  </div>
                  <p className="mt-4 text-sm leading-6 text-[#7e6258]">{active.subtitle}</p>
                </div>
              )}

              {active.type === "profile" && (
                <div className="flex h-full flex-col items-center justify-center text-center">
                  <div className="h-28 w-28 rounded-full bg-cover bg-center ring-4 ring-white shadow-lg" style={{ backgroundImage: "url('https://images.unsplash.com/photo-1544005313-94ddf0286df2?auto=format&fit=crop&w=500&q=80')" }} />
                  <h3 className="mt-5 text-3xl font-semibold">{active.title}</h3>
                  <p className="mt-3 max-w-sm leading-7 text-[#7e6258]">{active.subtitle}</p>
                  <div className="mt-6 rounded-full bg-white/80 px-5 py-2 text-sm text-[#a87b6d] shadow-sm">Remembered by 42 loved ones</div>
                </div>
              )}

              {active.type === "timeline" && (
                <div>
                  <h3 className="text-3xl font-semibold">{active.title}</h3>
                  <p className="mt-3 text-[#7e6258]">{active.subtitle}</p>
                  <div className="mt-7 space-y-4">
                    {[
                      ["1958", "Born in Ahmedabad, surrounded by family."],
                      ["1982", "Became a teacher and changed hundreds of lives."],
                      ["1991", "Started Sunday dinners that became family tradition."],
                      ["2024", "Her love became the thread everyone still holds."],
                    ].map(([year, text]) => (
                      <div key={year} className="flex gap-4 rounded-2xl bg-white/80 p-4 shadow-sm">
                        <span className="font-semibold text-[#a86f61]">{year}</span>
                        <p className="text-sm text-[#654d45]">{text}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {active.type === "memories" && (
                <div className="flex h-full flex-col justify-center">
                  <p className="text-sm uppercase tracking-[0.22em] text-[#a87b6d]">Memory Card</p>
                  <h3 className="mt-3 text-3xl font-semibold">{active.title}</h3>
                  <p className="mt-4 text-xl leading-9 text-[#654d45]">“{active.subtitle}”</p>
                  <div className="mt-6 rounded-2xl bg-white/80 p-4 text-sm text-[#80665d]">Added by her granddaughter · March 2026</div>
                </div>
              )}

              {active.type === "tributes" && (
                <div>
                  <h3 className="text-2xl font-semibold">{active.title}</h3>
                  <div className="mt-5 space-y-3">
                    {["She made everyone feel seen.", "Her laugh still lives in our home.", "I will carry her kindness forever.", "I still hear her saying, ‘eat first, worry later.’"].map((text, i) => (
                      <motion.div
                        key={text}
                        initial={{ opacity: 0, x: 24 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.14 }}
                        className="rounded-2xl bg-white/85 p-4 shadow-sm"
                      >
                        <p className="text-[#5d453e]">“{text}”</p>
                        <p className="mt-2 text-xs text-[#a87b6d]">Family tribute</p>
                      </motion.div>
                    ))}
                  </div>
                </div>
              )}

              {active.type === "voice" && (
                <div className="flex h-full flex-col justify-center">
                  <p className="text-sm uppercase tracking-[0.22em] text-[#a87b6d]">Audio Memory</p>
                  <h3 className="mt-3 text-3xl font-semibold">{active.title}</h3>
                  <p className="mt-4 leading-8 text-[#654d45]">{active.subtitle}</p>
                  <div className="mt-8 rounded-full bg-white/85 p-4 shadow-sm">
                    <div className="flex items-center gap-3">
                      <span className="flex h-10 w-10 items-center justify-center rounded-full bg-[#7f4f45] text-white">▶</span>
                      <div className="h-2 flex-1 rounded-full bg-[#ead5ca]"><div className="h-2 w-2/3 rounded-full bg-[#a86f61]" /></div>
                      <span className="text-xs text-[#a87b6d]">0:42</span>
                    </div>
                  </div>
                </div>
              )}

              {active.type === "letters" && (
                <div className="flex h-full flex-col justify-center">
                  <p className="text-sm uppercase tracking-[0.22em] text-[#a87b6d]">Private Letters</p>
                  <h3 className="mt-3 text-3xl font-semibold">{active.title}</h3>
                  <div className="mt-6 rounded-3xl bg-white/85 p-6 shadow-sm">
                    <p className="leading-8 text-[#654d45]">“I miss telling you about my day. I hope this little note reaches wherever love goes after goodbye.”</p>
                    <p className="mt-4 text-sm text-[#a87b6d]">Saved privately by family</p>
                  </div>
                </div>
              )}

              {active.type === "tree" && (
                <div className="flex h-full flex-col items-center justify-center text-center">
                  <h3 className="text-3xl font-semibold">{active.title}</h3>
                  <p className="mt-3 max-w-sm text-[#7e6258]">{active.subtitle}</p>
                  <div className="mt-8 grid grid-cols-3 gap-4">
                    {["Parents", "Aanya", "Children", "Grandkids", "Siblings", "Family"].map((node, i) => (
                      <div key={node} className={`rounded-2xl px-4 py-3 text-sm shadow-sm ${i === 1 ? "bg-[#7f4f45] text-white" : "bg-white/80 text-[#6f5149]"}`}>{node}</div>
                    ))}
                  </div>
                </div>
              )}

              {active.type === "traditions" && (
                <div>
                  <h3 className="text-3xl font-semibold">{active.title}</h3>
                  <p className="mt-3 text-[#7e6258]">{active.subtitle}</p>
                  <div className="mt-7 grid grid-cols-2 gap-3">
                    {["Favorite song", "Family recipe", "Holiday ritual", "Favorite saying", "Blessing", "Life lesson"].map((item) => (
                      <div key={item} className="rounded-2xl bg-white/80 p-4 text-center text-sm text-[#654d45] shadow-sm">{item}</div>
                    ))}
                  </div>
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>

        <div className="mt-4 flex gap-2 overflow-hidden">
          {previewSteps.map((item, i) => (
            <button
              key={item.label}
              onClick={() => setStep(i)}
              className={`h-2 rounded-full transition-all ${i === step ? "w-10 bg-[#7f4f45]" : "w-5 bg-[#ead5ca]"}`}
            />
          ))}
        </div>
      </div>
    </div>
  );
};

export default function HeartStringsUltimate() {
  const [index, setIndex] = useState(0);
  const active = useMemo(() => slides[index], [index]);

  useEffect(() => {
    const timer = setInterval(() => setIndex((current) => (current + 1) % slides.length), 7000);
    return () => clearInterval(timer);
  }, []);

  return (
    <main className="min-h-screen overflow-hidden bg-[#fff8f3] text-[#38231f]">
      <section className="relative min-h-screen">
        <AnimatePresence mode="wait">
          <motion.div
            key={index}
            initial={{ opacity: 0, scale: 1.04 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 1.2, ease: "easeOut" }}
            className="absolute inset-0 bg-cover bg-center"
            style={{ backgroundImage: `url(${active.image})` }}
          />
        </AnimatePresence>

        <div className="absolute inset-0 bg-[#4a2d29]/45" />
        <div className="absolute inset-0 bg-gradient-to-b from-[#3b211d]/70 via-[#7f4f45]/20 to-[#fff8f3]" />

        <nav className="relative z-10 mx-auto flex max-w-7xl items-center justify-between px-6 py-7 md:px-12">
          <div className="flex items-center gap-3 text-xl font-semibold tracking-tight text-white">
            <HeartStringsLogo />
            <span className="drop-shadow-sm">HeartStrings</span>
          </div>
          <div className="hidden gap-8 text-sm text-white/85 md:flex">
            <a href="#experience" className="hover:text-white">Preview</a>
            <a href="#how" className="hover:text-white">How it Works</a>
            <a href="#mission" className="hover:text-white">Mission</a>
            <a href="#contact" className="hover:text-white">Contact</a>
          </div>
          <a href="#contact"><Button dark={false}>Begin Their Story</Button></a>
        </nav>

        <div className="relative z-10 mx-auto flex min-h-[78vh] max-w-7xl items-center px-6 md:px-12">
          <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.85 }} className="max-w-3xl text-white">
            <h1 className="text-5xl font-semibold leading-[0.95] tracking-tight md:text-7xl lg:text-8xl">
              A memory your family can return to, again and again.
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-white/88 md:text-xl">
              One gentle scan opens a beautiful remembrance space where loved ones can revisit moments, add tributes, and feel connected no matter where they are.
            </p>
            <p className="mt-5 max-w-2xl border-l-2 border-white/60 pl-4 text-base font-medium leading-7 text-white md:text-lg">
              Every life leaves a HeartString. We help families weave it into a story that lasts.
            </p>
            <div className="mt-8 flex flex-col gap-4 sm:flex-row">
              <a href="#contact">
                <Button dark={false}>
                  Begin Their Story <span className="ml-2">→</span>
                </Button>
              </a>
              <a href="#experience">
                <Button>
                  See How It Looks <span className="ml-2">→</span>
                </Button>
              </a>
            </div>
          </motion.div>
        </div>

        <div className="absolute bottom-8 left-0 right-0 z-10 flex justify-center gap-3">
          {slides.map((_, i) => (
            <button key={i} onClick={() => setIndex(i)} className={`h-1.5 rounded-full transition-all ${i === index ? "w-12 bg-white" : "w-6 bg-white/40"}`} />
          ))}
        </div>
      </section>

      <FadeSection id="how" className="bg-[#fff8f3] px-6 py-24 text-[#38231f] md:px-12">
        <div className="mx-auto max-w-7xl">
          <p className="text-sm uppercase tracking-[0.25em] text-[#a87b6d]">How it works</p>
          <h2 className="mt-3 max-w-5xl text-4xl font-semibold tracking-tight md:text-6xl">You share their story. We help turn it into something your family can always come back to.</h2>
          <p className="mt-6 max-w-3xl text-lg leading-8 text-[#6f5149]">Fill out a short guided form with their name, photos, favorite memories, family details, and anything that made them special. From there, HeartStrings helps shape those details into a beautiful StoryThread connected to your remembrance keepsake.</p>
          <div className="mt-14 grid gap-6 md:grid-cols-4">
            {[
              ["1", "Fill out a gentle memory form with details about your loved one"],
              ["2", "Upload photos, stories, voice notes, and family connections"],
              ["3", "We turn everything into a warm, organized StoryThread"],
              ["4", "Their remembrance keepsake opens the page instantly with one scan"],
            ].map((item) => (
              <div key={item[0]} className="rounded-[2rem] border border-[#efd9cf] bg-white/70 p-7 shadow-sm shadow-rose-900/5">
                <div className="text-5xl font-semibold text-[#d8b5a7]">{item[0]}</div>
                <p className="mt-6 text-lg leading-8 text-[#4c332e]">{item[1]}</p>
              </div>
            ))}
          </div>
          <a href="#experience" className="mt-10 inline-flex rounded-full bg-[#7f4f45] px-7 py-3 text-sm font-medium text-white shadow-lg shadow-rose-900/10 transition hover:bg-[#6d4038]">See a preview of a StoryThread →</a>
        </div>
      </FadeSection>

      <FadeSection id="experience" className="bg-gradient-to-b from-[#fff8f3] to-[#f7e8df] px-6 py-24 text-[#38231f] md:px-12">
        <div className="mx-auto grid max-w-7xl gap-12 lg:grid-cols-2 lg:items-center">
          <div>
            <p className="text-sm uppercase tracking-[0.25em] text-[#a87b6d]">StoryThread preview</p>
            <h2 className="mt-3 text-4xl font-semibold tracking-tight md:text-6xl">A living thread of everything they meant to you.</h2>
            <p className="mt-6 text-lg leading-8 text-[#6f5149]">Not just a profile page — a gentle space that moves through their photos, stories, voice, family, traditions, and the love people still carry for them.</p>
            <div className="mt-8 space-y-4 text-[#6f5149]">
              <div className="flex items-center gap-3"><span className="text-[#a86f61]">›</span> Old photos, present memories, and family moments</div>
              <div className="flex items-center gap-3"><span className="text-[#a86f61]">›</span> Tribute notes that scroll like a wall of love</div>
              <div className="flex items-center gap-3"><span className="text-[#a86f61]">›</span> Family tree, private letters, voice memories, and traditions</div>
              <div className="flex items-center gap-3"><span className="text-[#a86f61]">›</span> A remembrance page that keeps growing with the family</div>
            </div>
          </div>
          <LegacyPreview />
        </div>
      </FadeSection>

      <FadeSection id="mission" className="bg-[#fffdfb] px-6 py-24 text-[#38231f] md:px-12">
        <div className="mx-auto grid max-w-7xl gap-12 lg:grid-cols-2 lg:items-center">
          <div>
            <p className="text-sm uppercase tracking-[0.25em] text-[#a87b6d]">Why HeartStrings exists</p>
            <h2 className="mt-3 text-4xl font-semibold tracking-tight md:text-6xl">Because love does not end where life does.</h2>
            <p className="mt-6 text-xl leading-9 text-[#6f5149]">There are voices we wish we could hear again, stories we do not want our children to forget, and little memories that become priceless after someone is gone. HeartStrings is built for that quiet ache — the desire to keep someone close without making remembrance feel heavy.</p>
            <p className="mt-5 text-lg leading-8 text-[#7e6258]">We want every family to have a place where presence can still be felt: in a photo, a message, a recipe, a blessing, a laugh, a note, or a story someone finally writes down.</p>
          </div>
          <div className="grid gap-4">
            <div className="h-64 rounded-[2rem] bg-cover bg-center shadow-xl" style={{ backgroundImage: "url('https://images.unsplash.com/photo-1529156069898-49953e39b3ac?auto=format&fit=crop&w=1200&q=80')" }} />
            <div className="grid grid-cols-2 gap-4">
              <div className="h-40 rounded-[2rem] bg-cover bg-center grayscale" style={{ backgroundImage: "url('https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=900&q=80')" }} />
              <div className="rounded-[2rem] bg-[#fff4ee] p-6 text-[#7f4f45] shadow-sm">
                <p className="text-3xl">♥</p>
                <p className="mt-4 leading-7">A place where families can feel their person’s love, not just remember their loss.</p>
              </div>
            </div>
          </div>
        </div>
      </FadeSection>

      <FadeSection id="contact" className="bg-gradient-to-b from-[#fffdfb] to-[#f2d8cd] px-6 py-20 text-center text-[#38231f] md:px-12">
        <p className="text-sm uppercase tracking-[0.25em] text-[#a87b6d]">Every life leaves a HeartString</p>
        <h2 className="mt-3 text-4xl font-semibold tracking-tight md:text-6xl">We help families weave it into a story that lasts.</h2>
        <p className="mx-auto mt-5 max-w-2xl text-lg leading-8 text-[#6f5149]">Create a private StoryThread filled with the memories, voices, and love your family never wants to lose.</p>
        <div className="mt-8 flex justify-center gap-4">
          <Button onClick={() => { window.location.href = "/workspace"; }}>Create a StoryThread</Button>
          <Button dark={false}>Contact Us</Button>
        </div>
      </FadeSection>
    </main>
  );
}
