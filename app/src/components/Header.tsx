import type { Session } from '../live/types.ts'

interface HeaderProps {
  session?: Session
  onSignIn: () => void
  onSignOut: () => void
}

// Caldova's mark: the business plugin's core on its orbit, with a skill, a Work IQ source and public context.
function Logo() {
  return (
    <svg className="logo" width="30" height="30" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <ellipse cx="16" cy="16" rx="13" ry="7.2" className="logo-orbit" transform="rotate(-24 16 16)" />
      <circle cx="16" cy="16" r="4.6" className="logo-core" />
      <circle cx="5.6" cy="21.4" r="2.2" className="logo-skill" />
      <circle cx="26.6" cy="10.4" r="2.2" className="logo-work" />
      <circle cx="21.5" cy="23.3" r="1.6" className="logo-web" />
    </svg>
  )
}

export function Header({ session, onSignIn, onSignOut }: HeaderProps) {
  return (
    <header className="topbar">
      <div className="brand">
        <Logo />
        <h1>Caldova Sales assistant</h1>
        {session?.notice && <span className="badge">{session.notice}</span>}
      </div>
      {session?.mode === 'live' && (
        <div className="account">
          {session.identity ? (
            <>
              <span className="user">{session.identity.name}</span>
              <button type="button" className="secondary" onClick={onSignOut}>Sign out</button>
            </>
          ) : (
            <button type="button" className="primary" onClick={onSignIn}>Sign in</button>
          )}
        </div>
      )}
    </header>
  )
}
