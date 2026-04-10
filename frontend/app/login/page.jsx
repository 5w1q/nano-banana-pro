'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const LoginPage = ({ onLogin }) => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      const response = await axios.post(`${API_BASE_URL}/auth/login`, {
        username,
        password
      }, {
        timeout: 10000
      });

      const { access_token, user } = response.data;
      
      localStorage.setItem('token', access_token);
      localStorage.setItem('user', JSON.stringify(user));
      
      onLogin(user);
    } catch (err) {
      console.error('登录错误:', err);
      if (err.code === 'ECONNABORTED' || err.message?.includes('timeout')) {
        setError('连接超时，请检查网络或后端服务是否正常运行');
      } else if (err.response?.status === 401) {
        setError('用户名或密码错误');
      } else if (err.response?.data?.detail) {
        setError(err.response.data.detail);
      } else {
        setError('登录失败，请检查用户名和密码');
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="ink-bg min-h-screen flex items-center justify-center">
      <div className="ink-texture"></div>
      <div className="ink-wash-1"></div>
      <div className="ink-wash-2"></div>
      <div className="ink-wash-3"></div>
      <div className="ink-wash-4"></div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="relative z-10 w-full max-w-md px-6"
      >
        <div className="jade-panel p-8 md:p-10">
          <div className="text-center mb-8">
            <h1 className="title-serif text-3xl text-ink-charcoal mb-2">Ab</h1>
            <p className="subtitle text-sm">Ink & Dream · AI Image Creation</p>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="mb-5">
              <label className="block text-sm font-medium text-ink-gray mb-2 tracking-wide">
                用户名
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="ink-input w-full"
                placeholder="请输入用户名"
                required
              />
            </div>

            <div className="mb-6">
              <label className="block text-sm font-medium text-ink-gray mb-2 tracking-wide">
                密码
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="ink-input w-full"
                placeholder="请输入密码"
                required
              />
            </div>

            {error && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="mb-4 p-3 bg-rouge/10 border border-rouge/20 rounded-lg text-rouge text-sm text-center"
              >
                {error}
              </motion.div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="btn-seal w-full"
            >
              {isLoading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  登录中...
                </span>
              ) : (
                <span>登录</span>
              )}
            </button>
          </form>
        </div>
      </motion.div>
    </div>
  );
};

export default LoginPage;
