
import { useState, useEffect } from 'react'

import Dashboard from './pages/Dashboard'
import LiveRecognition from './pages/LiveRecognition'
import LearningLab from './pages/LearningLab'
import Analytics from './pages/Analytics'
import HistoryPage from './pages/History'
import SettingsPage from './pages/Settings'

import {

  Hand,
  LayoutDashboard,
  Camera,
  BookOpen,
  BarChart3,
  History,
  Settings,
  Menu,
  X,
  Sun,
  Moon

} from 'lucide-react'


const navigation = [

  {
    name: 'Dashboard',
    icon: LayoutDashboard
  },

  {
    name: 'Live Recognition',
    icon: Camera
  },

  {
    name: 'Learning Lab',
    icon: BookOpen
  },

  {
    name: 'Analytics',
    icon: BarChart3
  },

  {
    name: 'History',
    icon: History
  },

  {
    name: 'Settings',
    icon: Settings
  }

]


function getSavedPreference(key, fallback) {

  try {

    return localStorage.getItem(key) ?? fallback

  } catch {

    return fallback
  }
}


export default function App() {

  const [page, setPage] =
    useState('Dashboard')

  const [language, setLanguage] =
    useState(() => {

      const saved = getSavedPreference(
        'signbridge_language',
        'ASL'
      )

      return saved === 'ISL'
        ? 'ISL'
        : 'ASL'
    })

  const [dark, setDark] =
    useState(() =>

      getSavedPreference(
        'signbridge_theme',
        'dark'
      ) !== 'light'

    )

  const [sidebar, setSidebar] =
    useState(false)


  const panel = dark
    ? 'bg-slate-900 border-slate-800'
    : 'bg-white border-slate-200'

  const muted = dark
    ? 'text-slate-400'
    : 'text-slate-500'


  // Save user preferences.

  useEffect(() => {

    try {

      localStorage.setItem(
        'signbridge_language',
        language
      )

      localStorage.setItem(
        'signbridge_theme',
        dark ? 'dark' : 'light'
      )

    } catch {

      // Application remains usable
      // if browser storage is disabled.
    }

  }, [language, dark])


  function navigate(name) {

    setPage(name)

    setSidebar(false)

    window.scrollTo({
      top: 0,
      behavior: 'auto'
    })
  }


  return (

    <div className={`min-h-screen ${
      dark
        ? 'bg-slate-950 text-white'
        : 'bg-slate-100 text-slate-900'
    }`}>

      {/* MOBILE OVERLAY */}

      {sidebar && (

        <div
          className="fixed inset-0
            bg-black/50 z-30 lg:hidden"
          onClick={() => setSidebar(false)}
        />

      )}


      {/* SIDEBAR */}

      <aside className={`fixed top-0 left-0
        h-screen w-64 border-r z-40
        flex flex-col
        transition-transform duration-300
        ${panel}
        ${
          sidebar
            ? 'translate-x-0'
            : '-translate-x-full'
        }
        lg:translate-x-0`}>

        <div className="p-6 flex items-center gap-3">

          <div className="bg-cyan-500/10
            p-3 rounded-xl">

            <Hand
              className="text-cyan-500"
              size={28}
            />

          </div>

          <div>

            <h1 className="font-bold text-lg">

              SignBridge

            </h1>

            <p className="text-cyan-500 text-xs">

              AI PRO

            </p>

          </div>

          <button
            className="ml-auto lg:hidden"
            onClick={() => setSidebar(false)}
            aria-label="Close menu"
          >

            <X size={20}/>

          </button>

        </div>


        {/* NAVIGATION */}

        <nav className="p-4 space-y-2
          flex-1 overflow-y-auto">

          <p className={`text-xs mb-4 ${muted}`}>

            MAIN MENU

          </p>

          {navigation.map(({ name, icon: Icon }) => (

            <button
              key={name}
              onClick={() => navigate(name)}
              aria-current={
                page === name
                  ? 'page'
                  : undefined
              }
              className={`w-full flex items-center
                gap-3 px-4 py-3 rounded-xl
                text-sm transition-colors ${
                  page === name
                    ? 'bg-cyan-500/10 text-cyan-500'
                    : `${muted} hover:bg-cyan-500/5`
                }`}
            >

              <Icon size={20}/>

              {name}

            </button>

          ))}

        </nav>


        {/* SIDEBAR FOOTER */}

        <div className="p-5 border-t
          border-slate-500/20">

          <p className="text-sm text-cyan-500">

            SignBridge AI Pro

          </p>

          <p className={`text-xs mt-1 ${muted}`}>

            Version 1.0.0

          </p>

          <p className={`text-xs mt-2 ${muted}`}>

            Local AI Workspace

          </p>

        </div>

      </aside>


      {/* MAIN WORKSPACE */}

      <main className="lg:ml-64">

        {/* HEADER */}

        <header className={`border-b px-5 py-4
          flex items-center justify-between
          gap-3 ${panel}`}>

          <div className="flex items-center gap-3">

            <button
              className="lg:hidden"
              onClick={() => setSidebar(true)}
              aria-label="Open menu"
            >

              <Menu/>

            </button>

            <h2 className="font-semibold">

              {page}

            </h2>

          </div>


          <div className="flex items-center gap-3">

            <select
              value={language}
              onChange={e =>
                setLanguage(e.target.value)
              }
              aria-label="Sign language"
              className={`border rounded-lg
                p-2 text-sm ${panel}`}
            >

              <option value="ASL">

                ASL

              </option>

              <option value="ISL">

                ISL

              </option>

            </select>

            <button
              onClick={() =>
                setDark(value => !value)
              }
              className={`border p-2
                rounded-lg ${panel}`}
              aria-label="Toggle color theme"
            >

              {dark
                ? <Sun size={20}/>
                : <Moon size={20}/>}

            </button>

          </div>

        </header>


        {/* PAGE CONTENT */}

        <div className="p-5 md:p-8">

          {page === 'Dashboard' ? (

            <Dashboard
              dark={dark}
              language={language}
              navigate={navigate}
            />

          ) : page === 'Live Recognition' ? (

            <LiveRecognition
              language={language}
              dark={dark}
            />

          ) : page === 'Learning Lab' ? (

            <LearningLab
              language={language}
              dark={dark}
            />

          ) : page === 'Analytics' ? (

            <Analytics dark={dark}/>

          ) : page === 'History' ? (

            <HistoryPage dark={dark}/>

          ) : page === 'Settings' ? (

            <SettingsPage
              dark={dark}
              setDark={setDark}
              language={language}
              setLanguage={setLanguage}
            />

          ) : null}


          {/* FOOTER */}

          <footer className={`text-center
            text-xs mt-10 ${muted}`}>

            SignBridge AI Pro | Intelligent
            Accessibility Platform

          </footer>

        </div>

      </main>

    </div>

  )
}
