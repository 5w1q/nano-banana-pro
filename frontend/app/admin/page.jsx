'use client';

import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const getAuthHeaders = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

export default function AdminPage() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [showEditForm, setShowEditForm] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  
  const [newUser, setNewUser] = useState({
    username: '',
    password: '',
    is_admin: false,
    is_active: true,
    allowed_models: ''
  });

  // 获取用户列表
  const fetchUsers = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_BASE_URL}/admin/users`, {
        headers: getAuthHeaders()
      });
      setUsers(response.data);
      setError('');
    } catch (err) {
      console.error('获取用户列表失败:', err);
      setError('获取用户列表失败: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  // 创建新用户
  const handleCreateUser = async (e) => {
    e.preventDefault();
    try {
      const userData = {
        ...newUser,
        allowed_models: newUser.allowed_models ? newUser.allowed_models.split(',').map(m => m.trim()) : null
      };
      
      await axios.post(`${API_BASE_URL}/admin/users`, userData, {
        headers: getAuthHeaders()
      });
      
      setNewUser({
        username: '',
        password: '',
        is_admin: false,
        is_active: true,
        allowed_models: ''
      });
      setShowCreateForm(false);
      fetchUsers();
    } catch (err) {
      console.error('创建用户失败:', err);
      alert('创建用户失败: ' + (err.response?.data?.detail || err.message));
    }
  };

  // 更新用户
  const handleUpdateUser = async (e) => {
    e.preventDefault();
    try {
      const userData = {
        ...editingUser,
        allowed_models: editingUser.allowed_models ? editingUser.allowed_models.split(',').map(m => m.trim()) : null
      };
      
      await axios.put(`${API_BASE_URL}/admin/users/${editingUser.id}`, userData, {
        headers: getAuthHeaders()
      });
      
      setShowEditForm(false);
      setEditingUser(null);
      fetchUsers();
    } catch (err) {
      console.error('更新用户失败:', err);
      alert('更新用户失败: ' + (err.response?.data?.detail || err.message));
    }
  };

  // 删除用户
  const handleDeleteUser = async (userId) => {
    if (!confirm('确定要删除这个用户吗？')) {
      return;
    }
    
    try {
      await axios.delete(`${API_BASE_URL}/admin/users/${userId}`, {
        headers: getAuthHeaders()
      });
      fetchUsers();
    } catch (err) {
      console.error('删除用户失败:', err);
      alert('删除用户失败: ' + (err.response?.data?.detail || err.message));
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-gray-300 border-t-blue-500 rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-6xl mx-auto">
        <div className="bg-white rounded-lg shadow-sm border p-6 mb-6">
          <div className="flex justify-between items-center mb-6">
            <h1 className="text-2xl font-bold text-gray-900">用户管理</h1>
            <button
              onClick={() => setShowCreateForm(true)}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              创建用户
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700">
              {error}
            </div>
          )}

          {/* 用户列表 */}
          <div className="overflow-x-auto">
            <table className="w-full table-auto">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 font-medium text-gray-700">用户名</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-700">管理员</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-700">状态</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-700">允许模型</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-700">创建时间</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-700">操作</th>
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="py-3 px-4 font-medium text-gray-900">{user.username}</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-1 rounded-full text-xs ${
                        user.is_admin 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-gray-100 text-gray-800'
                      }`}>
                        {user.is_admin ? '是' : '否'}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-1 rounded-full text-xs ${
                        user.is_active 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-red-100 text-red-800'
                      }`}>
                        {user.is_active ? '启用' : '禁用'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-sm text-gray-600">
                      {user.allowed_models && user.allowed_models.length > 0 
                        ? user.allowed_models.join(', ') 
                        : '全部模型'
                      }
                    </td>
                    <td className="py-3 px-4 text-sm text-gray-500">
                      {new Date(user.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex gap-2">
                        <button
                          onClick={() => {
                            setEditingUser({
                              ...user,
                              allowed_models: user.allowed_models ? user.allowed_models.join(', ') : ''
                            });
                            setShowEditForm(true);
                          }}
                          className="px-3 py-1 text-xs bg-blue-100 text-blue-800 rounded hover:bg-blue-200 transition-colors"
                        >
                          编辑
                        </button>
                        <button
                          onClick={() => handleDeleteUser(user.id)}
                          className="px-3 py-1 text-xs bg-red-100 text-red-800 rounded hover:bg-red-200 transition-colors"
                        >
                          删除
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            
            {users.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                暂无用户数据
              </div>
            )}
          </div>
        </div>

        {/* 创建用户表单 */}
        {showCreateForm && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 w-full max-w-md mx-4">
              <h2 className="text-xl font-bold mb-4">创建新用户</h2>
              <form onSubmit={handleCreateUser}>
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">用户名</label>
                  <input
                    type="text"
                    value={newUser.username}
                    onChange={(e) => setNewUser({...newUser, username: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">密码</label>
                  <input
                    type="password"
                    value={newUser.password}
                    onChange={(e) => setNewUser({...newUser, password: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">允许模型（用逗号分隔，留空表示全部）</label>
                  <input
                    type="text"
                    value={newUser.allowed_models}
                    onChange={(e) => setNewUser({...newUser, allowed_models: e.target.value})}
                    placeholder="nanobanana,seedream,zimage"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div className="mb-4 flex items-center">
                  <input
                    type="checkbox"
                    id="is_admin"
                    checked={newUser.is_admin}
                    onChange={(e) => setNewUser({...newUser, is_admin: e.target.checked})}
                    className="mr-2"
                  />
                  <label htmlFor="is_admin" className="text-sm font-medium text-gray-700">管理员</label>
                </div>
                <div className="mb-6 flex items-center">
                  <input
                    type="checkbox"
                    id="is_active"
                    checked={newUser.is_active}
                    onChange={(e) => setNewUser({...newUser, is_active: e.target.checked})}
                    className="mr-2"
                  />
                  <label htmlFor="is_active" className="text-sm font-medium text-gray-700">启用账户</label>
                </div>
                <div className="flex gap-3">
                  <button
                    type="submit"
                    className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    创建
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowCreateForm(false)}
                    className="flex-1 px-4 py-2 bg-gray-300 text-gray-700 rounded-lg hover:bg-gray-400 transition-colors"
                  >
                    取消
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* 编辑用户表单 */}
        {showEditForm && editingUser && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 w-full max-w-md mx-4">
              <h2 className="text-xl font-bold mb-4">编辑用户</h2>
              <form onSubmit={handleUpdateUser}>
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">用户名</label>
                  <input
                    type="text"
                    value={editingUser.username}
                    disabled
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg bg-gray-100"
                  />
                </div>
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">新密码（留空表示不修改）</label>
                  <input
                    type="password"
                    value={editingUser.password || ''}
                    onChange={(e) => setEditingUser({...editingUser, password: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">允许模型（用逗号分隔，留空表示全部）</label>
                  <input
                    type="text"
                    value={editingUser.allowed_models}
                    onChange={(e) => setEditingUser({...editingUser, allowed_models: e.target.value})}
                    placeholder="nanobanana,seedream,zimage"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div className="mb-4 flex items-center">
                  <input
                    type="checkbox"
                    id="edit_is_admin"
                    checked={editingUser.is_admin}
                    onChange={(e) => setEditingUser({...editingUser, is_admin: e.target.checked})}
                    className="mr-2"
                  />
                  <label htmlFor="edit_is_admin" className="text-sm font-medium text-gray-700">管理员</label>
                </div>
                <div className="mb-6 flex items-center">
                  <input
                    type="checkbox"
                    id="edit_is_active"
                    checked={editingUser.is_active}
                    onChange={(e) => setEditingUser({...editingUser, is_active: e.target.checked})}
                    className="mr-2"
                  />
                  <label htmlFor="edit_is_active" className="text-sm font-medium text-gray-700">启用账户</label>
                </div>
                <div className="flex gap-3">
                  <button
                    type="submit"
                    className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    保存
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setShowEditForm(false);
                      setEditingUser(null);
                    }}
                    className="flex-1 px-4 py-2 bg-gray-300 text-gray-700 rounded-lg hover:bg-gray-400 transition-colors"
                  >
                    取消
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}