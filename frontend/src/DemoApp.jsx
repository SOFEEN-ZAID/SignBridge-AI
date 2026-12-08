
import { useState } from 'react'

import {
  Hand,
  GitBranch,
  Camera,
  Brain,
  BookOpen,
  Database,
  Globe,
  Volume2,
  Copy,
  Trash2,
  Delete,
  ArrowRight,
  CheckCircle,
  Code2,
  Monitor,
  BarChart3,
  Shield,
  Sun,
  Moon
} from 'lucide-react'

const REPO =
  'https://GitBranch.com/SOFEEN-ZAID/SignBridge-AI'

const BASE = import.meta.env.BASE_URL

const ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('')

const MODELS = [
  ['ASL CNN', 97.22],
  ['ISL CNN', 100],
  ['ASL Random Forest', 98.51],
  ['ISL Random Forest', 99.84],
  ['ASL Improved Random Forest', 98.56],
  ['ASL LSTM', 100]
]

const SCREENSHOTS = [
  ['Main Dashboard', 'dashboard.png'],
  ['Live Recognition', 'recognition.png'],
  ['Learning Lab', 'learning.png'],
  ['Advanced Analytics', 'analytics.png'],
  ['Recognition History', 'history.png'],
  ['Application Settings', 'settings.png'],
  ['Desktop Application', 'desktop.png']
]

export default function DemoApp() {

  const [dark, setDark] = useState(true)
  const [sentence, setSentence] = useState('')
  const [language, setLanguage] = useState('ASL')
  const [message, setMessage] = useState('')

  const [target, setTarget] = useState('A')
  const [attempts, setAttempts] = useState(0)
  const [correct, setCorrect] = useState(0)
  const [feedback, setFeedback] = useState('')
  const [answered, setAnswered] = useState(false)

  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-600'

  const practiceAlphabet = ALPHABET.filter(
    letter => language === 'ISL' ||
      !['J', 'Z'].includes(letter)
  )

  const features = [
    {
      icon: Camera,
      title: 'Live Recognition',
      description:
        'Camera-based alphabet recognition using trained AI models in the Full AI Edition.'
    },
    {
      icon: Brain,
      title: 'Hybrid AI Engine',
      description:
        'CNN, Random Forest and LSTM models for static and dynamic sign recognition.'
    },
    {
      icon: BookOpen,
      title: 'Smart Learning Lab',
      description:
        'Personalized challenges, difficulty levels, XP and practice recommendations.'
    },
    {
      icon: Volume2,
      title: 'Accessible Communication',
      description:
        'Build text from recognized letters and convert sentences into speech.'
    },
    {
      icon: BarChart3,
      title: 'Advanced Analytics',
      description:
        'Explore model evaluation reports, dataset distribution and learning progress.'
    },
    {
      icon: Database,
      title: 'History Management',
      description:
        'Store, search and export recognition history using the local SQLite database.'
    }
  ]

  function addLetter(letter) {
    setSentence(old => (old + letter).slice(0, 500))
    setMessage('')
  }

  function speak() {

    if (!sentence.trim()) {
      setMessage('Enter a sentence first.')
      return
    }

    if (!('speechSynthesis' in window)) {
      setMessage('Speech is unavailable in this browser.')
      return
    }

    window.speechSynthesis.cancel()

    const speech = new SpeechSynthesisUtterance(sentence)

    speech.lang = 'en-IN'
    speech.rate = 0.9

    speech.onerror = () =>
      setMessage('Speech could not start in this browser.')

    speech.onend = () =>
      setMessage('Speech completed.')

    window.speechSynthesis.speak(speech)
  }

  async function copySentence() {

    try {
      await navigator.clipboard.writeText(sentence)
      setMessage('Sentence copied.')
    } catch {
      setMessage('Copy unavailable. Select the text manually.')
    }
  }

  function nextChallenge() {

    const options = practiceAlphabet.filter(
      letter => letter !== target
    )

    setTarget(
      options[Math.floor(Math.random() * options.length)]
    )

    setFeedback('')
    setAnswered(false)
  }

  function checkAnswer(letter) {

    if (answered) return

    setAttempts(old => old + 1)
    setAnswered(true)

    if (letter === target) {
      setCorrect(old => old + 1)
      setFeedback('Correct! Select Next Challenge.')
    } else {
      setFeedback(`The correct letter was ${target}.`)
    }
  }

  function changeLanguage(value) {
    setLanguage(value)
    setTarget('A')
    setAttempts(0)
    setCorrect(0)
    setFeedback('')
    setAnswered(false)
  }

  return (

    <div className={`min-h-screen ${
      dark
        ? 'bg-slate-950 text-white'
        : 'bg-slate-100 text-slate-900'
    }`}>

      {/* NAVIGATION */}

      <header className={`border-b ${panel}`}>

        <div className="max-w-7xl mx-auto px-5 py-5
          flex items-center justify-between gap-4">

          <div className="flex items-center gap-3">

            <Hand size={32} className="text-cyan-500"/>

            <div>
              <h1 className="font-bold text-lg">
                SignBridge AI Pro
              </h1>
              <p className="text-xs text-cyan-500">
                PUBLIC DEMO EDITION
              </p>
            </div>

          </div>

          <div className="flex items-center gap-4">

            <button
              onClick={() => setDark(old => !old)}
              aria-label="Toggle theme"
              className="p-2 rounded-lg bg-slate-500/10"
            >
              {dark ? <Sun/> : <Moon/>}
            </button>

            <a
              href={REPO}
              target="_blank"
              rel="noreferrer"
              aria-label="GitBranch repository"
            >
              <GitBranch size={25}/>
            </a>

          </div>

        </div>

      </header>

      <main className="max-w-7xl mx-auto p-5
        md:p-8 space-y-12">

        {/* HERO */}

        <section className="rounded-3xl p-8 md:p-16
          bg-gradient-to-br from-cyan-950
          via-slate-900 to-indigo-950 text-white
          border border-cyan-800">

          <p className="text-cyan-400 text-sm
            font-semibold tracking-widest">
            INTELLIGENT ACCESSIBILITY PLATFORM
          </p>

          <h2 className="text-4xl md:text-6xl
            font-bold mt-6 max-w-4xl">

            Bridging Communication
            <span className="text-cyan-400">
              {' '}Through AI
            </span>

          </h2>

          <p className="text-slate-300 mt-6
            max-w-2xl text-lg">

            An artificial intelligence project combining
            computer vision, machine learning and deep
            learning for ASL and ISL alphabet recognition.

          </p>

          <div className="flex flex-wrap gap-4 mt-8">

            <a
              href="#communication"
              className="bg-cyan-500 text-slate-950
                font-bold px-6 py-3 rounded-xl
                flex items-center gap-2"
            >
              Explore Demo
              <ArrowRight size={20}/>
            </a>

            <a
              href={REPO}
              target="_blank"
              rel="noreferrer"
              className="bg-white/10 px-6 py-3
                rounded-xl flex items-center gap-2"
            >
              <GitBranch size={20}/>
              Source Code
            </a>

          </div>

        </section>

        {/* DEMO NOTICE */}

        <section className="border border-cyan-500/30
          bg-cyan-500/5 rounded-2xl p-5">

          <h3 className="font-bold text-cyan-500
            flex items-center gap-2">

            <Globe size={22}/>
            About This Public Edition

          </h3>

          <p className={`mt-3 text-sm ${muted}`}>

            This website demonstrates the communication
            interface and learning workflow. Live camera
            recognition requires the local Python backend
            and trained AI models. The public edition does
            not perform AI sign recognition.

          </p>

        </section>

        {/* PROJECT STATISTICS */}

        <section className="grid grid-cols-2
          lg:grid-cols-4 gap-4">

          {[
            ['25,000', 'Processed Dataset Images'],
            ['50', 'Static Alphabet Classes'],
            ['6', 'Evaluated Models'],
            ['2', 'Supported Languages']
          ].map(([value, label]) => (

            <div
              key={label}
              className={`border rounded-2xl p-6 ${panel}`}
            >

              <h3 className="text-3xl font-bold
                text-cyan-500">

                {value}

              </h3>

              <p className={`text-sm mt-3 ${muted}`}>
                {label}
              </p>

            </div>

          ))}

        </section>

        {/* FEATURES */}

        <section>

          <h2 className="text-3xl font-bold mb-6">
            Full AI Edition Features
          </h2>

          <div className="grid md:grid-cols-2
            xl:grid-cols-3 gap-5">

            {features.map(item => {

              const Icon = item.icon

              return (

                <div
                  key={item.title}
                  className={`border rounded-2xl
                    p-6 ${panel}`}
                >

                  <Icon size={32} className="text-cyan-500"/>

                  <h3 className="text-xl font-bold mt-4">
                    {item.title}
                  </h3>

                  <p className={`text-sm mt-3 ${muted}`}>
                    {item.description}
                  </p>

                </div>

              )
            })}

          </div>

        </section>

        {/* COMMUNICATION DEMO */}

        <section
          id="communication"
          className={`border rounded-3xl p-6 md:p-8 ${panel}`}
        >

          <h2 className="text-2xl font-bold
            flex items-center gap-3">

            <Volume2 className="text-cyan-500"/>
            Interactive Communication Demo

          </h2>

          <p className={`mt-3 text-sm ${muted}`}>

            Manually select letters to build a sentence
            and convert it into speech. This is an
            interface demonstration, not AI recognition.

          </p>

          <div className="grid grid-cols-6
            sm:grid-cols-9 lg:grid-cols-13 gap-2 mt-6">

            {ALPHABET.map(letter => (

              <button
                key={letter}
                onClick={() => addLetter(letter)}
                className="rounded-xl p-3 font-bold
                  bg-slate-500/10 hover:bg-cyan-500
                  hover:text-slate-950 transition"
              >
                {letter}
              </button>

            ))}

          </div>

          <textarea
            value={sentence}
            onChange={e => setSentence(e.target.value)}
            maxLength={500}
            placeholder="Your sentence appears here..."
            className="w-full min-h-32 rounded-xl
              border border-slate-500/20
              bg-slate-500/5 p-5 mt-6 text-xl"
          />

          <p className={`text-xs mt-2 ${muted}`}>
            {sentence.length}/500 characters
          </p>

          <div className="flex flex-wrap gap-3 mt-5">

            <button
              onClick={() => addLetter(' ')}
              className="bg-slate-500/10 px-4 py-3 rounded-xl"
            >
              Space
            </button>

            <button
              onClick={() => setSentence(old => old.slice(0, -1))}
              className="bg-slate-500/10 px-4 py-3
                rounded-xl flex items-center gap-2"
            >
              <Delete size={18}/>
              Backspace
            </button>

            <button
              onClick={speak}
              className="bg-cyan-500 text-slate-950
                px-5 py-3 rounded-xl font-semibold
                flex items-center gap-2"
            >
              <Volume2 size={18}/>
              Speak
            </button>

            <button
              onClick={copySentence}
              className="bg-slate-500/10 px-4 py-3
                rounded-xl flex items-center gap-2"
            >
              <Copy size={18}/>
              Copy
            </button>

            <button
              onClick={() => {
                setSentence('')
                setMessage('')
                window.speechSynthesis?.cancel()
              }}
              className="bg-red-500/10 text-red-500
                px-4 py-3 rounded-xl flex items-center gap-2"
            >
              <Trash2 size={18}/>
              Clear
            </button>

          </div>

          {message && (
            <p role="status" className="mt-4 text-cyan-500">
              {message}
            </p>
          )}

        </section>

        {/* LEARNING DEMO */}

        <section className={`border rounded-3xl
          p-6 md:p-8 ${panel}`}>

          <h2 className="text-2xl font-bold
            flex items-center gap-3">

            <BookOpen className="text-purple-500"/>
            Learning Lab Preview

          </h2>

          <p className={`mt-3 text-sm ${muted}`}>

            Try a simple letter-matching challenge.
            This previews the learning interface.
            Camera-based sign evaluation is available
            in the Full AI Edition.

          </p>

          <div className="flex gap-3 mt-5">

            {['ASL', 'ISL'].map(item => (

              <button
                key={item}
                onClick={() => changeLanguage(item)}
                className={`px-5 py-3 rounded-xl ${
                  language === item
                    ? 'bg-cyan-500 text-slate-950'
                    : 'bg-slate-500/10'
                }`}
              >
                {item}
              </button>

            ))}

          </div>

          <div className="grid grid-cols-3 gap-3 mt-6">

            {[
              ['Attempts', attempts],
              ['Correct', correct],
              ['Score', attempts
                ? `${Math.round(correct / attempts * 100)}%`
                : '--']
            ].map(([label, value]) => (

              <div
                key={label}
                className="bg-slate-500/5 rounded-xl p-4"
              >
                <p className={`text-sm ${muted}`}>{label}</p>
                <h3 className="text-2xl font-bold mt-2">
                  {value}
                </h3>
              </div>

            ))}

          </div>

          <div className="text-center py-8">

            <p className={muted}>
              Select the matching letter
            </p>

            <h3 className="text-8xl font-bold
              text-cyan-500 mt-5">

              {target}

            </h3>

          </div>

          <div className="grid grid-cols-6
            sm:grid-cols-9 gap-2">

            {practiceAlphabet.map(letter => (

              <button
                key={letter}
                disabled={answered}
                onClick={() => checkAnswer(letter)}
                className="bg-slate-500/10 rounded-xl
                  p-3 font-semibold hover:bg-cyan-500
                  disabled:opacity-50"
              >
                {letter}
              </button>

            ))}

          </div>

          {feedback && (
            <p role="status" className="mt-5 text-cyan-500">
              {feedback}
            </p>
          )}

          <button
            onClick={nextChallenge}
            className="mt-5 bg-purple-600 text-white
              px-5 py-3 rounded-xl"
          >
            Next Challenge
          </button>

        </section>

        {/* MODEL PERFORMANCE */}

        <section className={`border rounded-3xl
          p-6 md:p-8 ${panel}`}>

          <h2 className="text-2xl font-bold mb-6">
            Model Evaluation Results
          </h2>

          <div className="space-y-5">

            {MODELS.map(([name, accuracy]) => (

              <div key={name}>

                <div className="flex justify-between
                  gap-3 text-sm mb-2">

                  <span>{name}</span>
                  <span>{accuracy.toFixed(2)}%</span>

                </div>

                <div className="h-3 rounded-full
                  bg-slate-500/20 overflow-hidden">

                  <div
                    className="h-full rounded-full
                      bg-gradient-to-r from-cyan-500
                      to-blue-500"
                    style={{ width: `${accuracy}%` }}
                  />

                </div>

              </div>

            ))}

          </div>

          <p className={`text-sm mt-6 ${muted}`}>

            These are previously recorded development
            evaluation results, not live recognition
            measurements. Independent signer validation
            remains future work.

          </p>

        </section>

        {/* SCREENSHOT GALLERY */}

        <section>

          <h2 className="text-3xl font-bold mb-6">
            Full Application Gallery
          </h2>

          <div className="grid md:grid-cols-2 gap-6">

            {SCREENSHOTS.map(([title, filename]) => (

              <div
                key={filename}
                className={`border rounded-2xl
                  overflow-hidden ${panel}`}
              >

                <a
                  href={`${BASE}screenshots/${filename}`}
                  target="_blank"
                  rel="noreferrer"
                >

                  <img
                    src={`${BASE}screenshots/${filename}`}
                    alt={title}
                    loading="lazy"
                    className="w-full aspect-video
                      object-contain bg-slate-950"
                  />

                </a>

                <h3 className="font-semibold p-5">
                  {title}
                </h3>

              </div>

            ))}

          </div>

        </section>

        {/* TECHNOLOGIES */}

        <section className={`border rounded-3xl
          p-6 md:p-8 ${panel}`}>

          <h2 className="text-2xl font-bold
            flex items-center gap-3">

            <Code2 className="text-cyan-500"/>
            Technologies Used

          </h2>

          <div className="flex flex-wrap gap-3 mt-6">

            {[
              'Python', 'React', 'FastAPI', 'OpenCV',
              'MediaPipe', 'TensorFlow', 'Keras',
              'Scikit-learn', 'CNN', 'Random Forest',
              'LSTM', 'SQLite', 'Recharts', 'Tkinter',
              'Tailwind CSS', 'GitBranch Pages'
            ].map(item => (

              <span
                key={item}
                className="px-4 py-2 rounded-xl
                  bg-cyan-500/10 text-cyan-500 text-sm"
              >
                {item}
              </span>

            ))}

          </div>

        </section>

        {/* FULL EDITION */}

        <section className={`border rounded-3xl
          p-8 ${panel}`}>

          <Monitor size={36} className="text-cyan-500"/>

          <h2 className="text-3xl font-bold mt-4">
            Explore the Full AI Edition
          </h2>

          <p className={`mt-4 ${muted}`}>

            Visit the GitBranch repository for source code,
            installation instructions and model
            preparation requirements.

          </p>

          <div className="space-y-3 mt-6">

            {[
              'Desktop and full-stack web application',
              'Real-time camera recognition',
              'AI-powered learning and analytics',
              'Local database and speech integration'
            ].map(item => (

              <div key={item} className="flex gap-3 items-center">
                <CheckCircle size={19} className="text-emerald-500"/>
                <span>{item}</span>
              </div>

            ))}

          </div>

          <a
            href={REPO}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-3
              mt-7 px-6 py-3 rounded-xl
              bg-cyan-500 text-slate-950 font-bold"
          >

            <GitBranch size={21}/>
            View GitBranch Repository

          </a>

        </section>

        {/* PRIVACY */}

        <section className={`flex items-start gap-3
          text-sm ${muted}`}>

          <Shield size={24} className="text-emerald-500"/>

          <p>

            This public demo does not request camera
            access or connect to the Python backend.
            Demo text and practice scores are held in
            temporary browser state. Speech processing
            depends on your browser and selected voice.

          </p>

        </section>

      </main>

      {/* FOOTER */}

      <footer className={`border-t p-8 text-center ${panel}`}>

        <Hand size={32} className="mx-auto text-cyan-500"/>

        <h3 className="text-xl font-bold mt-4">
          SignBridge AI Pro
        </h3>

        <p className={`mt-3 ${muted}`}>
          Developed by Sofeen Zaid
        </p>

        <p className={`text-sm mt-2 ${muted}`}>
          Artificial Intelligence and Machine Learning
        </p>

        <a
          href={REPO}
          target="_blank"
          rel="noreferrer"
          className="inline-block text-cyan-500 mt-4"
        >
          GitBranch Repository
        </a>

        <p className={`text-xs mt-6 ${muted}`}>
          Version 1.0.0 | Public Demonstration Edition
        </p>

      </footer>

    </div>

  )
}
