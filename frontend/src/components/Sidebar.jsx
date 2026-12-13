import {
  ChevronLeft,
  ChevronRight,
  LogIn,
  LogOut,
  MessageSquarePlus,
  MessagesSquare,
  Settings,
  X,
} from 'lucide-react';
import ChatHistory from './ChatHistory';
import ThemeSwitcher from './ThemeSwitcher';

const NAV_ITEMS = [
  { id: 'chat', label: 'AI Chat', icon: MessagesSquare },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({
  activePage,
  onNavigate,
  conversations,
  activeId,
  onNewChat,
  onSelectConversation,
  onRenameConversation,
  onDeleteConversation,
  theme,
  onToggleTheme,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
  user,
  onOpenAuth,
  onLogout,
}) {
  const sidebarContent = (
    <div className="flex h-full flex-col bg-white border-r border-slate-200 dark:bg-slate-950 dark:border-slate-800">
      {/* Brand header */}
      <div className="flex items-center justify-between px-3 py-3.5 border-b border-slate-200/80 dark:border-slate-800">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-xs font-bold text-sm">
            RC
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <div className="truncate text-sm font-bold text-slate-900 dark:text-white">
                Reasoning Chatbot
              </div>
              <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                KB & IF-THEN Rules
              </div>
            </div>
          )}
        </div>

        {/* Desktop collapse button */}
        <button
          type="button"
          onClick={onToggleCollapse}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-label="Toggle sidebar"
          className="hidden lg:inline-flex rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200 cursor-pointer"
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>

        {/* Mobile close button */}
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Close menu"
          className="lg:hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* New Chat Button */}
      <div className="p-3">
        <button
          type="button"
          onClick={() => {
            onNewChat?.();
            onNavigate?.('chat');
            onCloseMobile?.();
          }}
          title="New Chat"
          className={`flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3 py-2 text-xs font-semibold text-white shadow-xs transition-colors hover:bg-indigo-700 cursor-pointer ${
            collapsed ? 'px-0' : ''
          }`}
        >
          <MessageSquarePlus className="h-4 w-4 shrink-0" />
          {!collapsed && <span>New Chat</span>}
        </button>
      </div>

      {/* Navigation Shortcuts */}
      <nav className="px-2 space-y-0.5 pb-3 border-b border-slate-200/80 dark:border-slate-800">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                onNavigate?.(item.id);
                onCloseMobile?.();
              }}
              title={item.label}
              className={`flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2 text-xs font-medium transition-colors cursor-pointer ${
                collapsed ? 'justify-center' : ''
              } ${
                active
                  ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-200'
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </button>
          );
        })}
      </nav>

      {/* Chat History */}
      {!collapsed && (
        <div className="px-3 pt-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
          Conversations
        </div>
      )}
      <ChatHistory
        conversations={conversations}
        activeId={activeId}
        onSelect={(id) => {
          onSelectConversation?.(id);
          onNavigate?.('chat');
          onCloseMobile?.();
        }}
        onRename={onRenameConversation}
        onDelete={onDeleteConversation}
        collapsed={collapsed}
      />

      {/* Footer User & Theme Switcher */}
      <div className="border-t border-slate-200/80 p-3 space-y-2.5 dark:border-slate-800">
        {user ? (
          <div className={`flex items-center ${collapsed ? 'justify-center' : 'justify-between gap-2'}`}>
            {!collapsed && (
              <div className="flex items-center gap-2 min-w-0">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-xs font-bold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                  {user.name?.charAt(0)?.toUpperCase() || 'U'}
                </div>
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-slate-800 dark:text-slate-100">
                    {user.name}
                  </div>
                  <div className="truncate text-[10px] text-slate-400">{user.email}</div>
                </div>
              </div>
            )}
            <button
              type="button"
              onClick={onLogout}
              title="Sign out"
              aria-label="Sign out"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950 cursor-pointer"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => {
              onOpenAuth?.();
              onCloseMobile?.();
            }}
            title="Sign in or Register"
            className={`flex w-full items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-indigo-50 hover:border-indigo-300 hover:text-indigo-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 cursor-pointer ${
              collapsed ? 'justify-center px-0' : 'justify-center'
            }`}
          >
            <LogIn className="h-3.5 w-3.5 shrink-0" />
            {!collapsed && <span>Sign In / Register</span>}
          </button>
        )}

        <div className={`flex items-center ${collapsed ? 'justify-center' : 'justify-between'}`}>
          {!collapsed && (
            <span className="text-xs text-slate-500 dark:text-slate-400">Appearance</span>
          )}
          <ThemeSwitcher theme={theme} onToggle={onToggleTheme} compact={collapsed} />
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:block shrink-0 transition-all duration-200 ${
          collapsed ? 'w-[68px]' : 'w-72'
        }`}
      >
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs"
            onClick={onCloseMobile}
          />
          <div className="relative z-10 w-72 max-w-[85vw] h-full shadow-xl">
            {sidebarContent}
          </div>
        </div>
      )}
    </>
  );
}
