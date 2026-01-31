import React from 'react';

const UserList = ({ currentUser, activeUsers }) => {
  return (
    <div className="user-list">
      <h3>Active Users ({Object.keys(activeUsers).length + 1})</h3>
      <div className="user-items">
        {/* Current user */}
        <div className="user-item current-user">
          <div 
            className="user-color" 
            style={{ backgroundColor: currentUser.color }}
          ></div>
          <span className="user-name">{currentUser.username} (You)</span>
        </div>

        {/* Remote users */}
        {Object.entries(activeUsers).map(([userId, user]) => (
          <div key={userId} className="user-item">
            <div 
              className="user-color" 
              style={{ backgroundColor: user.color }}
            ></div>
            <span className="user-name">{user.username}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default UserList;
