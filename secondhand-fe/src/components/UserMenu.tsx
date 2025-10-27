import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, isAuthed, setToken } from '../api';

interface User {
  name: string;
  username: string;
  profile_picture_url?: string;
  is_registered: boolean;
}

interface UserMenuProps {
  style?: React.CSSProperties;
}

/**
 * UserMenu - Shows login button or user info based on auth status
 * Displays user's name and profile picture when logged in
 */
export default function UserMenu({ style }: UserMenuProps) {
  const navigate = useNavigate();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [showDropdown, setShowDropdown] = useState(false);

  useEffect(() => {
    if (isAuthed()) {
      fetchUser();
    } else {
      setLoading(false);
    }
  }, []);

  async function fetchUser() {
    try {
      const userData = await api.getCurrentUser();
      setUser(userData);
    } catch (err) {
      console.error('Failed to fetch user:', err);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    setToken(null);
    setUser(null);
    setShowDropdown(false);
    navigate('/');
  }

  if (loading) {
    return <div style={style}>Loading...</div>;
  }

  if (!isAuthed() || !user) {
    return (
      <Link to="/login" style={{ textDecoration: 'none', ...style }}>
        <button style={styles.loginBtn}>Sign In</button>
      </Link>
    );
  }

  return (
    <div style={{ position: 'relative', ...style }}>
      <button
        onClick={() => setShowDropdown(!showDropdown)}
        style={styles.userBtn}
      >
        {user.profile_picture_url ? (
          <img
            src={user.profile_picture_url}
            alt={user.name || user.username}
            style={styles.avatar}
            onError={(e) => {
              // Fallback to initials if image fails to load
              e.currentTarget.style.display = 'none';
              e.currentTarget.nextElementSibling!.setAttribute('style', 'display: flex');
            }}
          />
        ) : (
          <div style={styles.avatarPlaceholder}>
            {(user.name || user.username || 'U').charAt(0).toUpperCase()}
          </div>
        )}
        <span style={styles.userName}>{user.name || user.username}</span>
        <svg
          style={{
            width: 16,
            height: 16,
            marginLeft: 4,
            transform: showDropdown ? 'rotate(180deg)' : 'rotate(0deg)',
            transition: 'transform 0.2s',
          }}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M19 9l-7 7-7-7"
          />
        </svg>
      </button>

      {showDropdown && (
        <>
          {/* Backdrop to close dropdown when clicking outside */}
          <div
            style={styles.backdrop}
            onClick={() => setShowDropdown(false)}
          />
          <div style={styles.dropdown}>
            <Link
              to="/my/profile"
              style={styles.dropdownItem}
              onClick={() => setShowDropdown(false)}
            >
              My Profile
            </Link>
            <Link
              to="/my/negotiations"
              style={styles.dropdownItem}
              onClick={() => setShowDropdown(false)}
            >
              My Negotiations
            </Link>
            <Link
              to="/upload"
              style={styles.dropdownItem}
              onClick={() => setShowDropdown(false)}
            >
              Upload Item
            </Link>
            <Link
              to="/my/items"
              style={styles.dropdownItem}
              onClick={() => setShowDropdown(false)}
            >
              My Items
            </Link>
            <button
              onClick={handleLogout}
              style={{ ...styles.dropdownItem, width: '100%', border: 'none', background: 'none', cursor: 'pointer', color: '#dc2626' }}
            >
              Logout
            </button>
          </div>
        </>
      )}
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  loginBtn: {
    padding: '8px 16px',
    borderRadius: 8,
    background: '#4f46e5',
    color: '#fff',
    border: 'none',
    cursor: 'pointer',
    fontSize: 14,
    fontWeight: 600,
  },
  userBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: 8,
    padding: '6px 12px',
    borderRadius: 8,
    background: '#fff',
    border: '1px solid #e5e7eb',
    cursor: 'pointer',
    fontSize: 14,
  },
  avatar: {
    width: 32,
    height: 32,
    borderRadius: '50%',
    objectFit: 'cover',
  },
  avatarPlaceholder: {
    width: 32,
    height: 32,
    borderRadius: '50%',
    background: '#4f46e5',
    color: '#fff',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontWeight: 600,
    fontSize: 14,
  },
  userName: {
    fontWeight: 500,
  },
  backdrop: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    zIndex: 10,
  },
  dropdown: {
    position: 'absolute',
    top: '100%',
    right: 0,
    marginTop: 8,
    background: '#fff',
    border: '1px solid #e5e7eb',
    borderRadius: 8,
    boxShadow: '0 10px 25px rgba(0,0,0,0.1)',
    minWidth: 200,
    zIndex: 20,
    overflow: 'hidden',
  },
  dropdownItem: {
    display: 'block',
    padding: '12px 16px',
    color: '#111827',
    textDecoration: 'none',
    fontSize: 14,
    transition: 'background 0.15s',
    textAlign: 'left',
    ':hover': {
      background: '#f3f4f6',
    },
  },
};
