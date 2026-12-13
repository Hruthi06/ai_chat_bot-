import { useEffect, useState } from 'react';
import { LogIn, LogOut, Menu, Settings } from 'lucide-react';
import Sidebar from './components/Sidebar';
import ThemeSwitcher from './components/ThemeSwitcher';
import { useAuth } from './hooks/useAuth';
import { useConversations } from './hooks/useConversations';
import { useTheme } from './hooks/useTheme';
import AuthPage from './pages/AuthPage';
import ChatPage from './pages/Chat';
import SettingsPage from './pages/SettingsPage';
import { getHealth } from './services/api';

export default function App() {
  const { theme, toggleTheme } = useTheme();
  const { user, login, register, logout } = useAuth();
  const {
    conversations,
    activeConversation,
    activeId,
    createConversation,
    selectConversation,
    renameConversation,
    deleteConversation,
    addMessage,
    updateMessage,
    clearAllConversations,
  } = useConversations(user?.id || null);

  const [guestMode, setGuestMode] = useState(false);
  const [activePage, setActivePage] = useState('chat'); // chat | settings
  const [learningMode, setLearningMode] = useState('learning');
  const [domainMode, setDomainMode] = useState('mixed');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [aiStatus, setAiStatus] = useState({ checked: false, configured: false, offline: false });

  useEffect(() => {
    getHealth()
      .then((data) => {
        if (data && data.status === 'ok') {
          setAiStatus({ checked: true, configured: Boolean(data.ai_configured), offline: false });
        } else {
          setAiStatus({ checked: true, configured: false, offline: true });
        }
      })
      .catch(() => {
        setAiStatus({ checked: true, configured: false, offline: true });
      });
  }, []);

  if (!user && !guestMode) {
    return (
      <AuthPage
        onLogin={login}
        onRegister={register}
        onContinueGuest={() => setGuestMode(true)}
        theme={theme}
        onToggleTheme={toggleTheme}
      />
    );
  }

  const topTitle =
    activePage === 'settings'
      ? 'Settings'
      : activeConversation?.title && activeConversation.title !== 'New Chat'
      ? activeConversation.title
      : 'Reasoning Chatbot';

  return (
    <div className="flex h-screen w-full overflow-hidden bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        conversations={conversations}
        activeId={activeId}
        onNewChat={() => createConversation('New Chat')}
        onSelectConversation={selectConversation}
        onRenameConversation={renameConversation}
        onDeleteConversation={deleteConversation}
        theme={theme}
        onToggleTheme={toggleTheme}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
        user={user}
        onOpenAuth={() => setGuestMode(false)}
        onLogout={() => {
          logout();
          setGuestMode(false);
        }}
      />

      <div className="flex flex-1 flex-col min-w-0 min-h-0">
        {/* Clean Top Bar */}
        <header className="flex h-14 shrink-0 items-center justify-between gap-3 border-b border-slate-200 bg-white px-3 sm:px-5 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 cursor-pointer"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h2 className="truncate text-sm font-semibold text-slate-900 dark:text-white">
              {topTitle}
            </h2>
          </div>

          <div className="flex items-center gap-2">
            {aiStatus.checked && (
              <button
                type="button"
                onClick={() => setActivePage('settings')}
                title="Inspect backend & AI configuration"
                className={`hidden sm:inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium border cursor-pointer ${
                  aiStatus.offline
                    ? 'border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300'
                    : aiStatus.configured
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300'
                    : 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300'
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    aiStatus.offline
                      ? 'bg-rose-500'
                      : aiStatus.configured
                      ? 'bg-emerald-500'
                      : 'bg-amber-500'
                  }`}
                />
                {aiStatus.offline
                  ? 'Backend Offline'
                  : aiStatus.configured
                  ? 'AI + SymPy Ready'
                  : 'SymPy Ready (AI Key Missing)'}
              </button>
            )}

            <ThemeSwitcher theme={theme} onToggle={toggleTheme} compact />

            <button
              type="button"
              onClick={() => setActivePage((p) => (p === 'settings' ? 'chat' : 'settings'))}
              aria-label="Settings"
              title="Settings"
              className="rounded-xl p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white cursor-pointer"
            >
              <Settings className="h-4.5 w-4.5" />
            </button>

            {user ? (
              <button
                type="button"
                onClick={() => {
                  logout();
                  setGuestMode(false);
                }}
                title={`Signed in as ${user.name} — Click to sign out`}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-rose-50 hover:border-rose-200 hover:text-rose-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 cursor-pointer"
              >
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-indigo-100 text-[10px] font-bold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                  {user.name?.charAt(0)?.toUpperCase() || 'U'}
                </span>
                <span className="hidden md:inline">{user.name}</span>
                <LogOut className="h-3.5 w-3.5 text-slate-400" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setGuestMode(false)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
              >
                <LogIn className="h-3.5 w-3.5" />
                <span>Sign In</span>
              </button>
            )}
          </div>
        </header>

        <main className="flex-1 min-h-0 overflow-y-auto">
          {activePage === 'chat' ? (
            <ChatPage
              conversation={activeConversation}
              onAddMessage={addMessage}
              onUpdateMessage={updateMessage}
              learningMode={learningMode}
              domainMode={domainMode}
              onChangeDomainMode={setDomainMode}
              onOpenSettings={() => setActivePage('settings')}
            />
          ) : (
            <SettingsPage
              theme={theme}
              onToggleTheme={toggleTheme}
              learningMode={learningMode}
              onChangeLearningMode={setLearningMode}
              domainMode={domainMode}
              onChangeDomainMode={setDomainMode}
              onClearHistory={clearAllConversations}
            />
          )}
        </main>
      </div>
    </div>
  );
}
