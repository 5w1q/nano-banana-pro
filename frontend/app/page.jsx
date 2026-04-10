'use client';

import React, { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { FixedSizeGrid as Grid } from 'react-window';
import AutoSizer from 'react-virtualized-auto-sizer';
import LoginPage from './login/page';
import { toast } from 'sonner';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const PAGE_SIZE = 20;
const THUMBNAIL_WIDTH = 400;

const getAuthHeaders = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

const getStoredUser = () => {
  try {
    const userStr = localStorage.getItem('user');
    return userStr ? JSON.parse(userStr) : null;
  } catch {
    return null;
  }
};

// 🚀 将后端存的内网地址，自动转换为前端可访问的外网/自定义域名（绝对防崩版）
const formatPublicUrl = (url) => {
  if (!url) return '';
  let finalUrl = typeof url === 'string' ? url : (url.url || url.thumbnail || url.original || '');
  
  // 💥 防崩绝对核心：如果剥离到最后它还不是一个字符串，直接返回空！绝不允许它往下执行导致崩溃！
  if (typeof finalUrl !== 'string') return '';
  
  // 拦截内网地址，替换为你 .env 中的自定义域名
  if (finalUrl.includes('-internal.aliyuncs.com')) {
    finalUrl = finalUrl.replace(
      'http://oss-ap-southeast-1-internal.aliyuncs.com', 
      'https://img.sayhi-ai-nanobanana.asia'
    );
    // 保底机制：如果协议没匹配上，直接强行把 -internal 删掉走公网
    finalUrl = finalUrl.replace('-internal', '');
  }
  return finalUrl;
};

// ============================================
// 🚀 核心图片压缩器 (大厂标配：长边1536，质量0.8)
// ============================================
const compressImage = async (file) => new Promise(resolve => {
  // 如果不是图片，或者已经是 gif (通常不压gif)，直接返回原文件
  if (!file.type.startsWith('image/') || file.type === 'image/gif') {
    return resolve(file);
  }

  const reader = new FileReader();
  reader.onload = e => {
    const img = new Image();
    img.onload = () => {
      let { width, height } = img;
      
      // 限制长边最大为 1536 像素
      if (width > 1536 || height > 1536) {
        const ratio = Math.min(1536 / width, 1536 / height);
        width *= ratio; 
        height *= ratio;
      }
      
      const canvas = document.createElement('canvas');
      canvas.width = width; 
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      
      // 填充白色背景，防止透明png压成jpg后变黑底
      if (file.type !== 'image/png') {
         ctx.fillStyle = '#fff';
         ctx.fillRect(0, 0, width, height);
      }
      
      ctx.drawImage(img, 0, 0, width, height);
      
      // 统一转为 jpeg，质量设为 80%
      canvas.toBlob(
        blob => {
          // 构造新的 File 对象，保持原有文件名，但扩展名改为 .jpg
          const newFileName = file.name.replace(/\.[^/.]+$/, "") + ".jpg";
          resolve(new File([blob], newFileName, { type: 'image/jpeg' }));
        }, 
        'image/jpeg', 
        0.8
      );
    };
    img.src = e.target.result;
  };
  reader.readAsDataURL(file);
});

// ============================================
// Toast 提示组件
// ============================================
const Toast = ({ message, type, onClose }) => {
  useEffect(() => {
    const timer = setTimeout(onClose, 3000);
    return () => clearTimeout(timer);
  }, [onClose]);

  return (
    <motion.div
      initial={{ opacity: 0, y: -20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -20, scale: 0.95 }}
      className={`fixed top-6 left-1/2 -translate-x-1/2 z-50 px-6 py-3 rounded-xl backdrop-blur-xl border shadow-lg ${
        type === 'success'
          ? 'bg-jade/20 border-jade/30 text-jade'
          : type === 'error'
          ? 'bg-rouge/20 border-rouge/30 text-rouge'
          : 'bg-white/60 border-white/40 text-ink-gray'
      }`}
    >
      <span className="text-sm font-medium tracking-wide">{message}</span>
    </motion.div>
  );
};

// ============================================
// 图片加载组件（带错误处理和重试）
// ============================================
const LazyImage = ({ src, alt, onClick, className }) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const maxRetries = 3;

  useEffect(() => {
    // 重置状态当 src 改变时
    setLoaded(false);
    setError(false);
    setRetryCount(0);
  }, [src]);

  const handleError = () => {
    if (retryCount < maxRetries) {
      // 重试加载
      setRetryCount(prev => prev + 1);
      setLoaded(false);
      // 添加随机参数避免缓存
      const retrySrc = src + (src.includes('?') ? '&' : '?') + '_retry=' + Date.now();
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => setLoaded(true);
      img.onerror = handleError;
      img.src = retrySrc;
    } else {
      setError(true);
    }
  };

  if (error) {
    return (
      <div 
        className={`${className} bg-ink-stone/10 flex flex-col items-center justify-center cursor-pointer`}
        onClick={onClick}
      >
        <svg className="w-8 h-8 text-ink-faint/50 mb-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
        </svg>
        <span className="text-xs text-ink-faint">加载失败</span>
      </div>
    );
  }

  return (
    <>
      {!loaded && (
        <div className={`${className} bg-ink-stone/10 flex items-center justify-center`}>
          <div className="w-6 h-6 border-2 border-ink-faint/30 border-t-ink-faint/60 rounded-full animate-spin" />
        </div>
      )}
      <img
        src={src}
        alt={alt}
        onClick={onClick}
        onLoad={() => setLoaded(true)}
        onError={handleError}
        crossOrigin="anonymous"
        referrerPolicy="no-referrer"
        className={`${className} ${loaded ? 'opacity-100' : 'opacity-0'} transition-opacity duration-300`}
      />
    </>
  );
};

// ============================================
// 带错误处理的图片组件 (绝对防崩装甲版)
// ============================================
const ImageWithFallback = ({ img, idx, onImageClick }) => {
  const [error, setError] = useState(false);
  const [loading, setLoading] = useState(true);

  const handleLoad = () => { setLoading(false); setError(false); };
  const handleError = () => { setLoading(false); setError(true); };

  // 💥 核心防崩逻辑：不管 img 传进来是个什么鬼（null, undefined, 字符串, 对象），安全拦截！
  let imageSrc = '';
  let originalSrc = '';

  try {
    if (typeof img === 'string') {
      imageSrc = img;
      originalSrc = img;
    } else if (img && typeof img === 'object') {
      imageSrc = img.thumbnail || img.url || img.original || '';
      originalSrc = img.original || img.url || imageSrc;
    }
  } catch (e) {
    console.error("解析图片地址出错，已安全拦截:", e);
  }

  // 如果解析不到合法的字符串，直接显示占位图，绝不让 React 崩溃！
  if (error || !imageSrc || typeof imageSrc !== 'string') {
    return (
      <div className="w-full aspect-square bg-ink-stone/10 rounded-xl flex flex-col items-center justify-center">
        <div className="w-6 h-6 border-2 border-ink-faint/30 border-t-ink-faint/60 rounded-full animate-spin mb-2" />
        <span className="text-xs text-ink-faint">图片处理中...</span>
      </div>
    );
  }

  return (
    <div
      className="relative group cursor-pointer overflow-hidden rounded-xl"
      onClick={() => onImageClick(originalSrc)}
    >
      {loading && (
        <div className="absolute inset-0 bg-ink-stone/10 flex items-center justify-center z-10">
          <div className="w-6 h-6 border-2 border-ink-faint/30 border-t-ink-faint/60 rounded-full animate-spin" />
        </div>
      )}
      <img
        src={imageSrc}
        alt={`生成结果 ${idx + 1}`}
        onLoad={handleLoad}
        onError={handleError}
        className="w-full aspect-square object-cover transition-transform duration-500 group-hover:scale-105"
      />
    </div>
  );
};

// ============================================
// 任务卡片组件 (修复重叠 & 标签闭合 & 居中版 & 复制按钮回归)
// ============================================
const TaskCard = React.forwardRef(({ task, onRetry, onImageClick, onDelete, onCancel }, ref) => {
  const [showDelete, setShowDelete] = useState(false);
  const [progress, setProgress] = useState(0);
  const progressTimerRef = useRef(null);

  useEffect(() => {
    const isActive = task.status === 'queued' || task.status === 'processing';
    if (isActive) {
      setProgress(0);
      progressTimerRef.current = setInterval(() => {
        setProgress((prev) => {
          if (prev < 60) return prev + Math.floor(Math.random() * 5) + 2;
          if (prev < 90) return prev + Math.floor(Math.random() * 3) + 1;
          if (prev < 98) return prev + 0.5;
          return 98;
        });
      }, 500);
    } else {
      if (progressTimerRef.current) clearInterval(progressTimerRef.current);
      setProgress(task.status === 'completed' || task.status === 'succeeded' ? 100 : 0);
    }
    return () => { if (progressTimerRef.current) clearInterval(progressTimerRef.current); };
  }, [task.status]);

  const getStatusDisplay = () => {
    switch (task.status) {
      case 'queued': return { text: '排队中', color: 'text-gold', bg: 'bg-gold/10', border: 'border-gold/20' };
      case 'processing': return { text: '生成中', color: 'text-ink-gray', bg: 'bg-ink-gray/10', border: 'border-ink-gray/20' };
      case 'completed':
      case 'succeeded': return { text: '已完成', color: 'text-jade', bg: 'bg-jade/10', border: 'border-jade/20' };
      case 'failed': return { text: '失败', color: 'text-rouge', bg: 'bg-rouge/10', border: 'border-rouge/20' };
      case 'cancelled': return { text: '已取消', color: 'text-ink-faint', bg: 'bg-ink-faint/10', border: 'border-ink-faint/20' };
      default: return { text: '未知', color: 'text-ink-faint', bg: 'bg-ink-faint/10', border: 'border-ink-faint/20' };
    }
  };

  const statusDisplay = getStatusDisplay();
  const isCompleted = task.status === 'completed' || task.status === 'succeeded';
  
  const getImages = () => {
    if (task.thumbnailUrls && task.thumbnailUrls.length > 0) {
      return task.thumbnailUrls.map((thumb, idx) => ({ thumbnail: thumb, original: task.images?.[idx] || thumb }));
    }
    if (task.images && task.images.length > 0) return task.images.map(img => ({ thumbnail: img, original: img }));
    return [];
  };

  const images = getImages();

  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      className="bg-white/40 backdrop-blur-xl rounded-2xl border border-white/30 overflow-hidden shadow-sm hover:shadow-md transition-shadow relative"
      onMouseEnter={() => setShowDelete(true)}
      onMouseLeave={() => setShowDelete(false)}
    >
      {/* 删除按钮 */}
      <AnimatePresence>
        {showDelete && (
          <motion.button
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={() => onDelete(task.id)}
            className="absolute top-2 right-2 z-20 w-7 h-7 rounded-full bg-ink-charcoal/70 flex items-center justify-center transition-colors"
          >
            <svg className="w-3.5 h-3.5 text-white/80" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </motion.button>
        )}
      </AnimatePresence>

      <div className={`px-4 py-2 ${statusDisplay.bg} border-b ${statusDisplay.border} flex justify-between items-center`}>
        <span className={`text-xs font-medium ${statusDisplay.color}`}>{statusDisplay.text}</span>
        <span className="text-xs text-ink-faint">{new Date(task.createdAt || task.created_at).toLocaleTimeString()}</span>
      </div>

      <div className="p-4">
        {/* 复制提示词按钮 */}
        <div className="flex items-start gap-2 mb-3">
          <p className="text-sm text-ink-gray line-clamp-2 flex-1" title={task.prompt}>
            {task.prompt}
          </p>
          <button
            onClick={async (e) => {
              e.stopPropagation();
              try {
                await navigator.clipboard.writeText(task.prompt);
                toast.success('已复制提示词');
              } catch (err) {
                const textarea = document.createElement('textarea');
                textarea.value = task.prompt;
                textarea.style.position = 'fixed';
                textarea.style.opacity = '0';
                document.body.appendChild(textarea);
                textarea.select();
                try {
                  document.execCommand('copy');
                  toast.success('已复制提示词');
                } catch (fallbackErr) {
                  toast.error('浏览器限制，请手动划选复制');
                } finally {
                  document.body.removeChild(textarea);
                }
              }
            }}
            className="shrink-0 p-1 text-ink-faint hover:text-ink-gray transition-colors"
            title="复制提示词"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </button>
        </div>

        {/* --- 生成中：Flex 布局彻底解决重叠 --- */}
        {(task.status === 'queued' || task.status === 'processing') && (
          <div className="aspect-square bg-ink-stone/5 rounded-xl flex flex-col p-5 relative">
            <div className="flex-1 flex items-center justify-center">
              <div className="relative w-12 h-12">
                <div className="absolute inset-0 bg-ink-stone/20 rounded-full animate-pulse" />
              </div>
            </div>
            <div className="w-full mb-6">
              <div className="flex justify-end mb-1.5">
                <span className="text-[11px] font-bold text-jade">{Math.floor(progress)}%</span>
              </div>
              <div className="w-full bg-ink-stone/10 rounded-full h-1.5 overflow-hidden">
                <div className="bg-jade h-1.5 rounded-full transition-all duration-300" style={{ width: `${progress}%` }} />
              </div>
            </div>
            <button
              onClick={(e) => { e.stopPropagation(); onCancel(task.id); }}
              className="w-full py-2 bg-rouge/10 hover:bg-rouge/20 text-rouge/80 rounded-lg text-xs font-medium transition-colors"
            >
              取消任务
            </button>
          </div>
        )}

        {/* --- 已完成状态 (居中优化版) --- */}
        {isCompleted && images.length > 0 && (
          <div className="flex justify-center flex-wrap gap-2 w-full">
            {images.map((img, idx) => (
              <div 
                key={idx} 
                className={images.length === 1 ? "w-full" : "w-[calc(50%-4px)]"}
              >
                <ImageWithFallback 
                  img={img} 
                  idx={idx} 
                  onImageClick={onImageClick} 
                />
              </div>
            ))}
          </div>
        )}

        {/* --- 失败/已取消状态 --- */}
        {task.status === 'failed' && (
          <div className="aspect-square bg-rouge/5 rounded-xl flex flex-col items-center justify-center">
            <p className="text-xs text-rouge/70 mb-3 text-center px-4">{task.error || '生成失败'}</p>
            <button onClick={() => onRetry(task)} className="px-4 py-1.5 bg-rouge/20 text-rouge rounded-lg text-xs font-medium">重试</button>
          </div>
        )}

        {task.status === 'cancelled' && (
          <div className="aspect-square bg-ink-stone/5 rounded-xl flex flex-col items-center justify-center">
            <p className="text-xs text-ink-faint mb-3">任务已取消</p>
            <button onClick={() => onRetry(task)} className="px-4 py-1.5 bg-ink-stone/20 text-ink-gray rounded-lg text-xs font-medium">重新生成</button>
          </div>
        )}
      </div>
    </motion.div>
  );
});

TaskCard.displayName = 'TaskCard';

// ============================================
// 图片预览弹窗（支持滚轮缩放 - 极致性能 GPU 加速版 + 绝对防崩装甲）
// ============================================
const ImageModal = ({ image, onClose }) => {
  const [scale, setScale] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [isImgLoaded, setIsImgLoaded] = useState(false);
  const containerRef = useRef(null);

  // 💥 防崩绝对核心 1：安全解析图片地址，不管传进来的是什么，都给它洗白成字符串！
  const displayUrl = typeof image === 'string' ? image : (image?.original || image?.url || image?.thumbnail || '');

  // 滚轮缩放
  const handleWheel = (e) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? -0.1 : 0.1;
    setScale(prev => Math.min(Math.max(0.5, prev + delta), 5));
  };

  // 拖拽移动
  const handleMouseDown = (e) => {
    if (scale > 1) {
      setIsDragging(true);
      setDragStart({ x: e.clientX - position.x, y: e.clientY - position.y });
    }
  };

  const handleMouseMove = (e) => {
    if (isDragging && scale > 1) {
      setPosition({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y
      });
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  // 重置缩放和位置
  const resetTransform = () => {
    setScale(1);
    setPosition({ x: 0, y: 0 });
  };

  // 键盘事件
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
      if (e.key === '0') resetTransform();
      if (e.key === '+' || e.key === '=') setScale(prev => Math.min(prev + 0.2, 5));
      if (e.key === '-') setScale(prev => Math.max(prev - 0.2, 0.5));
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  // 💥 防崩绝对核心 2：必须放在所有 Hook 之后。如果解析后依然没有有效地址，直接不渲染弹窗，防止 React 崩溃！
  if (!displayUrl || typeof displayUrl !== 'string') return null;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
      onClick={onClose}
    >
      {/* 操作提示 */}
      <div className="absolute top-4 left-1/2 -translate-x-1/2 flex items-center gap-4 text-white/60 text-sm bg-black/30 px-4 py-2 rounded-full backdrop-blur-sm z-10">
        <span>滚轮缩放</span>
        <span>|</span>
        <span>拖拽移动</span>
        <span>|</span>
        <span>ESC关闭</span>
        <span>|</span>
        <span>缩放: {(scale * 100).toFixed(0)}%</span>
      </div>

      <motion.div
        ref={containerRef}
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.9, opacity: 0 }}
        className="relative max-w-4xl max-h-[90vh] overflow-hidden"
        onClick={(e) => e.stopPropagation()}
        onWheel={handleWheel}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        style={{ cursor: scale > 1 ? (isDragging ? 'grabbing' : 'grab') : 'default' }}
      >
        {/* 新增：如果大图还没加载完，显示一个极具质感的水墨风加载圈 */}
        {!isImgLoaded && (
          <div className="absolute inset-0 flex items-center justify-center z-10">
            <div className="w-12 h-12 border-4 border-white/20 border-t-white rounded-full animate-spin drop-shadow-lg"></div>
          </div>
        )}

        {/* 🚀 性能拉满的 GPU 加速版图片组件 */}
        <img
          src={displayUrl} /* 💥 换成净化后的 displayUrl */
          alt="预览"
          decoding="async" 
          onLoad={() => setIsImgLoaded(true)} 
          className={`max-w-full max-h-[85vh] rounded-2xl shadow-2xl will-change-transform ${isImgLoaded ? 'opacity-100' : 'opacity-0'} transition-opacity duration-500`}
          style={{
            transform: `scale(${scale}) translate3d(${position.x / scale}px, ${position.y / scale}px, 0)`,
          }}
          draggable={false}
        />
        
        {/* 缩放控制按钮 */}
        <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex items-center gap-2 bg-black/50 px-4 py-2 rounded-full backdrop-blur-sm">
          <button
            onClick={(e) => { e.stopPropagation(); setScale(prev => Math.max(prev - 0.2, 0.5)); }}
            className="w-8 h-8 flex items-center justify-center text-white hover:bg-white/20 rounded-full transition-colors"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 12H4" />
            </svg>
          </button>
          <button
            onClick={(e) => { e.stopPropagation(); resetTransform(); }}
            className="px-3 py-1 text-white text-sm hover:bg-white/20 rounded-full transition-colors"
          >
            重置
          </button>
          <button
            onClick={(e) => { e.stopPropagation(); setScale(prev => Math.min(prev + 0.2, 5)); }}
            className="w-8 h-8 flex items-center justify-center text-white hover:bg-white/20 rounded-full transition-colors"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
          </button>
        </div>

        {/* 关闭按钮 */}
        <button
          onClick={onClose}
          className="absolute -top-12 right-0 text-white/80 hover:text-white transition-colors"
        >
          <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        {/* 下载按钮 */}
        <button
          onClick={() => {
            const link = document.createElement('a');
            link.href = displayUrl; /* 💥 换成净化后的 displayUrl */
            link.download = `generated-image-${Date.now()}.png`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
          }}
          className="absolute -bottom-12 left-1/2 -translate-x-1/2 px-6 py-2 bg-white/20 hover:bg-white/30 text-white rounded-xl backdrop-blur-xl transition-colors text-sm"
        >
          下载图片
        </button>
      </motion.div>
    </motion.div>
  );
};

// ============================================
// 主组件
// ============================================
const ImageGenerator = () => {
  const [currentUser, setCurrentUser] = useState(null);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);
  
  const [prompt, setPrompt] = useState('');
  const [model, setModel] = useState('nanobanannanapro');
  const [resolution, setResolution] = useState('1K');
  const [aspectRatio, setAspectRatio] = useState('1:1');
  const [generationCount, setGenerationCount] = useState(1);
  const [mode, setMode] = useState('text2image');
  const [imageFile, setImageFile] = useState(null);
  const [imageFiles, setImageFiles] = useState([]);

  const [tasks, setTasks] = useState([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [selectedImage, setSelectedImage] = useState(null);
  
  const [historyPage, setHistoryPage] = useState(1);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [hasMoreHistory, setHasMoreHistory] = useState(true);

  const fileInputRef = useRef(null);
  const multiFileInputRef = useRef(null);
  
  const [isDraggingSingle, setIsDraggingSingle] = useState(false);
  const [isDraggingMulti, setIsDraggingMulti] = useState(false);
  const dragCounterSingle = useRef(0);
  const dragCounterMulti = useRef(0);

  useEffect(() => {
    const user = getStoredUser();
    if (user) {
      setCurrentUser(user);
    }
    setIsCheckingAuth(false);
    
    // dragover 必须阻止默认行为才能允许 drop
    const handleDragOver = (e) => {
      e.preventDefault();
    };
    
    // drop 事件：只阻止非上传区域的默认行为
    const handleDrop = (e) => {
      const target = e.target;
      const isUploadZone = target?.closest?.('.upload-zone');
      if (!isUploadZone) {
        e.preventDefault();
      }
    };
    
    window.addEventListener('dragover', handleDragOver);
    window.addEventListener('drop', handleDrop);
    
    return () => {
      window.removeEventListener('dragover', handleDragOver);
      window.removeEventListener('drop', handleDrop);
    };
  }, []);

  const handleLogin = (user) => {
    setCurrentUser(user);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setCurrentUser(null);
    setTasks([]);
  };

// ============================================
  // 万能图片解析器：专门对付后端乱七八糟的 JSON 字符串
  // ============================================
  const parseImageField = (field) => {
    if (!field) return [];
    if (Array.isArray(field)) return field;
    if (typeof field === 'string') {
      const trimmed = field.trim();
      // 如果它伪装成了 JSON 字符串，强行剥开它！
      if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
        try {
          const parsed = JSON.parse(trimmed);
          return Array.isArray(parsed) ? parsed : [parsed];
        } catch (e) {
          return [field];
        }
      }
      return [field];
    }
    return [field];
  };

  // ============================================
  // 加载历史记录（万能解析 + 强制纠偏版）
  // ============================================
  const loadHistory = useCallback(async (page = 1, append = false) => {
    if (page === 1) {
      setIsLoadingHistory(true);
    }
    try {
      const response = await axios.get(`${API_BASE_URL}/tasks/history`, {
        params: { page, limit: PAGE_SIZE, thumbnail_width: THUMBNAIL_WIDTH },
        headers: getAuthHeaders()
      });
      
      const responseData = response.data;
      const historyTasks = Array.isArray(responseData) 
        ? responseData 
        : (responseData.tasks || responseData.items || responseData.data || []);
        
      const total = responseData.total || historyTasks.length;
      const total_pages = responseData.total_pages || 1;
      
      const formattedTasks = historyTasks.map(task => {
        // 🚀 终极解析：把可能被序列化成 JSON 字符串的字段，全部强行反序列化！
        let rawImages = parseImageField(task.image_urls);
        if (rawImages.length === 0) rawImages = parseImageField(task.image_url);

        let rawThumbnails = parseImageField(task.thumbnail_urls);
        if (rawThumbnails.length === 0) rawThumbnails = parseImageField(task.thumbnail_url);

        // 🚀 使用 formatPublicUrl 彻底净化内网幽灵地址，并过滤掉解析失败的垃圾数据
        const safeImages = rawImages.map(formatPublicUrl).filter(url => url && typeof url === 'string' && url.startsWith('http'));
        const safeThumbnails = rawThumbnails.map(formatPublicUrl).filter(url => url && typeof url === 'string' && url.startsWith('http'));

        const hasImages = safeImages.length > 0 || safeThumbnails.length > 0;
        
        // 💥 强制纠偏：只要提取出了干净的图片网址，就算后端还在说排队中，前端也强行给它宣判“已完成”！
        const actualStatus = (task.status === 'queued' || task.status === 'processing') && hasImages 
          ? 'completed' 
          : task.status;

        return {
          ...task,
          status: actualStatus,
          createdAt: task.created_at || task.createdAt || new Date().toISOString(),
          images: safeImages.length > 0 ? safeImages : null,
          thumbnailUrls: safeThumbnails.length > 0 ? safeThumbnails : null
        };
      });
      
      if (append) {
        setTasks(prev => [...prev, ...formattedTasks]);
      } else {
        setTasks(formattedTasks);
      }
      
      setHistoryTotal(total);
      setHasMoreHistory(page < total_pages);
      setHistoryPage(page);
    } catch (error) {
      console.error('加载历史记录失败:', error);
      if (error.response?.status === 401) {
        handleLogout();
        toast.error('登录已过期，请重新登录');
      } else {
        toast.error('加载历史记录失败');
      }
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  // ============================================
  // 初始化：当用户存在时，首次加载历史记录
  // ============================================
  useEffect(() => {
    if (currentUser) {
      loadHistory(1, false);
    }
  }, [loadHistory, currentUser]);

  // ============================================
  // 🚀 补回防崩：加载更多历史记录
  // ============================================
  const loadMoreHistory = useCallback(() => {
    if (!hasMoreHistory || isLoadingHistory) return;
    loadHistory(historyPage + 1, true);
  }, [hasMoreHistory, isLoadingHistory, historyPage, loadHistory]);

// ============================================
  // 任务轮询 Hook (防崩溃 + 新任务内网转化版)
  // ============================================
  useEffect(() => {
    const pollTasks = async () => {
      const processingTasks = tasks.filter(t => t.status === 'queued' || t.status === 'processing');

      for (const task of processingTasks) {
        try {
          const response = await axios.get(`${API_BASE_URL}/check-status/${task.id}`);
          const { status, result, error, position, estimated_wait } = response.data;

          setTasks(prev => prev.map(t => {
            if (t.id !== task.id) return t;

            if (status === 'completed' || status === 'succeeded') {
              let rawImages = [];
              // 🚀 防崩解析：不管后端传什么牛鬼蛇神，安全地把它抽成数组
              if (result) {
                if (Array.isArray(result)) {
                  rawImages = result;
                } else if (typeof result === 'string') {
                  rawImages = [result];
                } else if (typeof result === 'object') {
                  const extracted = result.image_urls || result.images || result.image_url;
                  rawImages = Array.isArray(extracted) ? extracted : (extracted ? [extracted] : []);
                }
              }
              
              // 🚀 核心修复：在这里调用刚才的防崩转化器，把轮询回来的内网图瞬间洗白！
              const safeImages = rawImages.map(formatPublicUrl).filter(Boolean);

              return { 
                ...t, 
                status: 'completed', 
                images: safeImages.length > 0 ? safeImages : null, 
                position: null, 
                estimatedWait: null 
              };
            } else if (status === 'failed') {
              return { ...t, status: 'failed', error: error || '生成失败', position: null, estimatedWait: null };
            } else if (status === 'queued') {
              return { ...t, position, estimatedWait: estimated_wait };
            }
            return t;
          }));
        } catch (error) {
          console.error('轮询任务状态失败:', error);
        }
      }
    };

    const interval = setInterval(pollTasks, 2000);
    return () => clearInterval(interval);
  }, [tasks]);

  // ============================================
  // 删除任务
  // ============================================
  const handleDelete = async (taskId) => {
    if (!confirm('确定要删除这个任务吗？')) {
      return;
    }

    try {
      await axios.delete(`${API_BASE_URL}/tasks/${taskId}`, {
        headers: getAuthHeaders()
      });
      setTasks(prev => prev.filter(t => t.id !== taskId));
      toast.success('任务已删除');
    } catch (error) {
      console.error('删除任务失败:', error);
      if (error.response?.status === 401) {
        handleLogout();
        toast.error('登录已过期，请重新登录');
      } else {
        toast.error('删除任务失败');
      }
    }
  };

  // ============================================
  // 取消任务
  // ============================================
  const handleCancel = async (taskId) => {
    try {
      await axios.post(`${API_BASE_URL}/cancel/${taskId}`, {}, {
        headers: getAuthHeaders()
      });
      setTasks(prev => prev.map(t => 
        t.id === taskId ? { ...t, status: 'cancelled', error: '任务已取消' } : t
      ));
      toast.success('任务已取消');
    } catch (error) {
      console.error('取消任务失败:', error);
      if (error.response?.status === 401) {
        handleLogout();
        toast.error('登录已过期，请重新登录');
      } else {
        toast.error(error.response?.data?.detail || '取消任务失败');
      }
    }
  };

  // ============================================
  // 🚀 图片上传处理 (带压缩)
  // ============================================
  const handleImageUpload = async (e) => {
    const file = e.target.files[0];
    if (file) {
      try {
        const compressedFile = await compressImage(file);
        setImageFile(compressedFile);
      } catch (err) {
        console.error("压缩图片失败", err);
        setImageFile(file); // 失败就原图直上
      }
    }
  };

  const handleRemoveImage = () => {
    setImageFile(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleMultiImageUpload = async (e) => {
    const files = Array.from(e.target.files);
    if (files.length > 0) {
      try {
        const compressedFiles = await Promise.all(files.map(compressImage));
        setImageFiles(prev => [...prev, ...compressedFiles]);
      } catch (err) {
         console.error("压缩多图失败", err);
         setImageFiles(prev => [...prev, ...files]);
      }
    }
  };

  const handleRemoveMultiImage = (index) => {
    setImageFiles(prev => prev.filter((_, i) => i !== index));
  };

  const handleRemoveAllImages = () => {
    setImageFiles([]);
    if (multiFileInputRef.current) multiFileInputRef.current.value = '';
  };

  // ============================================
  // 辅助函数
  // ============================================
  const getAvailableResolutions = (currentModel) => {
    const resolutions = {
      nanobanana: [
        { value: '1K', label: '1K' },
        { value: '2K', label: '2K' },
        { value: '4K', label: '4K' }
      ],
      nanobanannanapro: [
        { value: '1K', label: '1K' },
        { value: '2K', label: '2K' },
        { value: '4K', label: '4K' }
      ]
    };
    return resolutions[currentModel] || resolutions.nanobanana;
  };

  const getAvailableAspectRatios = () => [
    { value: '1:1', label: '1:1' },
    { value: '9:16', label: '9:16' },
    { value: '16:9', label: '16:9' },
    { value: '4:3', label: '4:3' },
    { value: '3:4', label: '3:4' }
  ];

  const handleModelChange = (newModel) => {
    setModel(newModel);
    setResolution('1K');
  };

  // ============================================
  // 提交任务（核心逻辑）
  // ============================================
  const handleGenerate = async () => {
    if (!prompt.trim()) {
      toast.error('请输入提示词');
      return;
    }

    setIsSubmitting(true);

    try {
      // 准备图片数据
      let imageBase64 = '';
      let imageBase64List = [];
      let imageUrl = '';
      let imageUrlList = [];

      if (mode === 'image2image') {
        if (imageFiles.length > 0) {
          for (const file of imageFiles) {
            const base64 = await new Promise((resolve) => {
              const reader = new FileReader();
              reader.onloadend = () => resolve(reader.result.split(',')[1]);
              reader.readAsDataURL(file);
            });
            imageBase64List.push(base64);
          }
        } else if (imageFile) {
          const base64 = await new Promise((resolve) => {
            const reader = new FileReader();
            reader.onloadend = () => resolve(reader.result.split(',')[1]);
            reader.readAsDataURL(imageFile);
          });
          imageBase64 = base64;
        }
      }

      console.log('Submitting task...', { prompt, model, mode, imageUrl, imageUrlList });
      const response = await axios.post(`${API_BASE_URL}/generate-image`, {
        image_base64: imageBase64,
        image_base64_list: imageBase64List,
        image_url: imageUrl,
        image_url_list: imageUrlList,
        prompt: prompt,
        negative_prompt: '',
        parameters: {
          strength: 70,
          resolution: resolution,
          aspect_ratio: aspectRatio,
          generation_count: generationCount
        },
        model: model,
        mode: mode
      }, {
        timeout: 60000,
        headers: getAuthHeaders()
      });

      console.log('Task submitted successfully:', response.data);
      const { task_id } = response.data;
      
      if (!task_id) {
        throw new Error('服务器未返回任务ID');
      }

      // 立即添加到任务队列
      const newTask = {
        id: task_id,
        prompt: prompt,
        status: 'queued',
        images: null,
        error: null,
        createdAt: new Date().toISOString(),
        position: null,
        estimatedWait: null
      };

      setTasks(prev => [newTask, ...prev]);
      toast.success('任务已提交，正在后台生成...');

      // 清空提示词（可选）
      // setPrompt('');

    } catch (error) {
      let errorMessage = '提交任务失败';
      if (error.response?.status === 401) {
        handleLogout();
        errorMessage = '登录已过期，请重新登录';
      } else if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail;
      } else if (error.message) {
        errorMessage = error.message;
      }
      toast.error(errorMessage);
    } finally {
      setTimeout(() => setIsSubmitting(false), 500);
    }
  };

  // ============================================
  // 重试任务
  // ============================================
  const handleRetry = (failedTask) => {
    setPrompt(failedTask.prompt);
    handleGenerate();
  };

  return (
    <div className="ink-bg min-h-screen">
      {isCheckingAuth ? (
        <div className="min-h-screen flex items-center justify-center">
          <div className="w-12 h-12 border-2 border-ink-faint/30 border-t-ink-faint/60 rounded-full animate-spin" />
        </div>
      ) : !currentUser ? (
        <LoginPage onLogin={handleLogin} />
      ) : (
        <>
          <div className="ink-texture"></div>
          <div className="ink-wash-1"></div>
          <div className="ink-wash-2"></div>
          <div className="ink-wash-3"></div>
          <div className="ink-wash-4"></div>



          <AnimatePresence>
            {selectedImage && (
              <ImageModal
                image={selectedImage}
                onClose={() => setSelectedImage(null)}
              />
            )}
          </AnimatePresence>

          <motion.header
            className="relative z-10 py-6 px-8"
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, ease: "easeOut" }}
          >
            <div className="max-w-7xl mx-auto">
              <div className="text-center">
                <h1 className="title-serif text-4xl md:text-5xl text-ink-charcoal mb-2">
                  Ab
                </h1>
                <p className="subtitle text-sm md:text-base">Ink & Dream · AI Image Creation</p>
                <div className="flex items-center justify-center gap-4 mt-3">
                  <span className="text-xs text-ink-faint">
                    欢迎，{currentUser.username}
                    {currentUser.is_admin && <span className="ml-1 text-gold">(管理员)</span>}
                  </span>
                  {currentUser.is_admin && (
                    <a 
                      href="/admin" 
                      className="text-xs text-blue-600 hover:text-blue-800 transition-colors"
                    >
                      管理用户
                    </a>
                  )}
                  <button
                    onClick={handleLogout}
                    className="text-xs text-ink-faint hover:text-rouge transition-colors"
                  >
                    退出登录
                  </button>
                </div>
              </div>
            </div>
          </motion.header>

      {/* Main Content */}
      <main className="relative z-10 py-6 px-6">
        <div className="max-w-7xl mx-auto">
          {/* Mode Selection */}
          <motion.div
            className="mb-8 flex justify-center gap-4"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <button
              onClick={() => setMode('text2image')}
              className={`mode-btn ${mode === 'text2image' ? 'active' : ''}`}
            >
              <span className="tracking-wide">文生图</span>
            </button>
            <button
              onClick={() => setMode('image2image')}
              className={`mode-btn ${mode === 'image2image' ? 'active' : ''}`}
            >
              <span className="tracking-wide">图生图</span>
            </button>
          </motion.div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
            {/* Left Panel - Inputs (占5列) */}
            <motion.div
              className="lg:col-span-5 jade-panel p-8 md:p-10 h-fit"
              initial={{ opacity: 0, x: -30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.8, delay: 0.2 }}
            >
              <h2 className="title-serif text-lg mb-6 text-ink-charcoal border-b border-ink-stone/10 pb-3">
                {mode === 'text2image' ? '文生图' : '图生图'}
              </h2>

              {/* Model Selection */}
              <div className="mb-5">
                <label className="block text-sm font-medium text-ink-gray mb-2 tracking-wide">模型</label>
                <select
                  value={model}
                  onChange={(e) => handleModelChange(e.target.value)}
                  className="ink-input w-full"
                >
                  <option value="nanobanana">Nano Banana</option>
                  <option value="nanobanannanapro">Nano Banana Pro</option>
                </select>
              </div>

              {/* Image Upload */}
              <AnimatePresence>
                {mode === 'image2image' && (
                  <motion.div
                    className="mb-5"
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                  >
                    <label className="block text-sm font-medium text-ink-gray mb-2 tracking-wide">上传图片</label>

                    {/* Single Image */}
                    <div 
                      className={`upload-zone mb-3 ${imageFile ? 'has-file' : ''} ${isDraggingSingle ? 'dragging' : ''}`}
                      onDragEnter={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        dragCounterSingle.current++;
                        if (dragCounterSingle.current === 1) {
                          setIsDraggingSingle(true);
                        }
                      }}
                      onDragOver={(e) => { e.preventDefault(); e.stopPropagation(); e.dataTransfer.dropEffect = 'copy'; }}
                      onDragLeave={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        dragCounterSingle.current--;
                        if (dragCounterSingle.current === 0) {
                          setIsDraggingSingle(false);
                        }
                      }}
                      onDrop={async (e) => { // 🚀 修改为 async 支持 await 压缩
                        e.preventDefault();
                        e.stopPropagation();
                        dragCounterSingle.current = 0;
                        setIsDraggingSingle(false);
                        const files = Array.from(e.dataTransfer.files).filter(f => f.type.startsWith('image/'));
                        if (files.length > 0) {
                          try {
                            const compressed = await compressImage(files[0]);
                            setImageFile(compressed);
                          } catch (err) {
                            setImageFile(files[0]);
                          }
                        }
                      }}
                    >
                      {imageFile ? (
                        <div className="flex flex-col items-center gap-2 w-full">
                          <img
                            src={URL.createObjectURL(imageFile)}
                            alt="Preview"
                            className="max-h-32 w-auto object-contain rounded-lg shadow"
                          />
                          <p className="text-xs text-ink-gray truncate max-w-full">{imageFile.name}</p>
                          <button onClick={handleRemoveImage} className="text-xs text-rouge hover:text-rouge-dark">
                            移除
                          </button>
                        </div>
                      ) : (
                        <div className="flex flex-col items-center gap-2">
                          <input type="file" ref={fileInputRef} onChange={handleImageUpload} accept="image/*" className="hidden" />
                          <div className="flex items-center gap-2">
                            <button onClick={() => fileInputRef.current.click()} className="px-4 py-2 bg-white/50 hover:bg-white/70 rounded-lg text-sm text-ink-gray border border-ink-stone/10">
                              选择图片
                            </button>
                            <span className="text-xs text-ink-faint">或拖拽图片到此处</span>
                          </div>
                          {isDraggingSingle && (
                            <div className="absolute inset-0 bg-jade/10 border-2 border-dashed border-jade/50 rounded-lg flex items-center justify-center">
                              <span className="text-sm text-jade">释放以上传图片</span>
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Multiple Images */}
                    <div 
                      className={`upload-zone ${isDraggingMulti ? 'dragging' : ''}`}
                      onDragEnter={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        dragCounterMulti.current++;
                        if (dragCounterMulti.current === 1) {
                          setIsDraggingMulti(true);
                        }
                      }}
                      onDragOver={(e) => { e.preventDefault(); e.stopPropagation(); e.dataTransfer.dropEffect = 'copy'; }}
                      onDragLeave={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        dragCounterMulti.current--;
                        if (dragCounterMulti.current === 0) {
                          setIsDraggingMulti(false);
                        }
                      }}
                      onDrop={async (e) => { // 🚀 修改为 async 支持 await 压缩
                        e.preventDefault();
                        e.stopPropagation();
                        dragCounterMulti.current = 0;
                        setIsDraggingMulti(false);
                        const files = Array.from(e.dataTransfer.files).filter(f => f.type.startsWith('image/'));
                        if (files.length > 0) {
                          try {
                            const compressedFiles = await Promise.all(files.map(compressImage));
                            setImageFiles(prev => [...prev, ...compressedFiles]);
                          } catch (err) {
                            setImageFiles(prev => [...prev, ...files]);
                          }
                        }
                      }}
                    >
                      <div className="flex justify-between items-center mb-2">
                        <span className="text-xs text-ink-gray">多图</span>
                        <input type="file" ref={multiFileInputRef} onChange={handleMultiImageUpload} accept="image/*" multiple className="hidden" />
                        <button onClick={() => multiFileInputRef.current.click()} className="px-3 py-1 bg-white/50 hover:bg-white/70 rounded-lg text-xs text-ink-gray border border-ink-stone/10">
                          选择多张
                        </button>
                      </div>
                      <div className="text-center py-2 text-xs text-ink-faint">
                        拖拽多张图片到此处
                      </div>
                      {imageFiles.length > 0 && (
                        <div className="grid grid-cols-5 gap-1.5 mt-2">
                          {imageFiles.map((file, idx) => (
                            <div key={idx} className="relative group">
                              <img src={URL.createObjectURL(file)} className="w-full aspect-square object-cover rounded-md" />
                              <button onClick={() => handleRemoveMultiImage(idx)} className="absolute -top-1 -right-1 w-4 h-4 bg-rouge text-white rounded-full text-xs opacity-0 group-hover:opacity-100">×</button>
                            </div>
                          ))}
                        </div>
                      )}
                      {isDraggingMulti && (
                        <div className="absolute inset-0 bg-jade/10 border-2 border-dashed border-jade/50 rounded-lg flex items-center justify-center">
                          <span className="text-sm text-jade">释放以上传图片</span>
                        </div>
                      )}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>

              {/* Prompt */}
              <div className="mb-5">
                <label className="block text-sm font-medium text-ink-gray mb-2 tracking-wide">提示词</label>
                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="描述你想要的画面..."
                  className="ink-input w-full h-24 resize-none text-sm"
                />
              </div>

              {/* Parameters */}
              <div className="grid grid-cols-3 gap-4 mb-6">
                <div>
                  <label className="block text-sm text-ink-gray mb-2 tracking-wide">尺寸</label>
                  <select value={aspectRatio} onChange={(e) => setAspectRatio(e.target.value)} className="ink-input w-full py-3">
                    {getAvailableAspectRatios().map(r => <option key={r.value} value={r.value}>{r.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm text-ink-gray mb-2 tracking-wide">分辨率</label>
                  <select value={resolution} onChange={(e) => setResolution(e.target.value)} className="ink-input w-full py-3">
                    {getAvailableResolutions(model).map(r => <option key={r.value} value={r.value}>{r.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm text-ink-gray mb-2 tracking-wide">数量</label>
                  <select
                    value={generationCount}
                    onChange={(e) => setGenerationCount(parseInt(e.target.value))}
                    className="ink-input w-full py-3"
                  >
                    <option value="1">1</option>
                    {[2,3,4].map(n => <option key={n} value={n}>{n}</option>)}
                  </select>
                </div>
              </div>

              {/* Submit Button */}
              <button
                onClick={handleGenerate}
                disabled={isSubmitting}
                className="btn-seal w-full"
              >
                {isSubmitting ? (
                  <span className="flex items-center justify-center gap-2">
                    <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    提交中...
                  </span>
                ) : (
                  <span>开始创作</span>
                )}
              </button>
            </motion.div>

            {/* Right Panel - Task Gallery (占7列) */}
            <motion.div
              className="lg:col-span-7"
              initial={{ opacity: 0, x: 30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.8, delay: 0.3 }}
            >
              <div className="jade-panel p-6 md:p-8">
                <div className="flex items-center justify-between mb-6 border-b border-ink-stone/10 pb-4">
                  <h2 className="title-serif text-lg text-ink-charcoal">生成记录</h2>
                  <span className="text-xs text-ink-faint">
                    {tasks.filter(t => t.status === 'queued' || t.status === 'processing').length} 个任务进行中
                  </span>
                </div>

                {isLoadingHistory ? (
                  <div className="aspect-[4/3] flex flex-col items-center justify-center text-ink-faint">
                    <div className="relative w-12 h-12 mb-4">
                      <div className="absolute inset-0 bg-gradient-to-br from-ink-stone/20 to-transparent rounded-full animate-pulse" />
                      <div className="absolute inset-2 bg-gradient-to-br from-ink-stone/15 to-transparent rounded-full animate-pulse" style={{ animationDelay: '0.5s' }} />
                    </div>
                    <p className="text-sm tracking-wide">加载中...</p>
                  </div>
                ) : tasks.length === 0 ? (
                  <div className="aspect-[4/3] flex flex-col items-center justify-center text-ink-faint">
                    <div className="w-20 h-20 rounded-full bg-ink-stone/5 flex items-center justify-center mb-4">
                      <svg className="w-8 h-8 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                      </svg>
                    </div>
                    <p className="text-sm tracking-wide">暂无生成记录</p>
                    <p className="text-xs mt-1 opacity-60">点击左侧"开始创作"提交任务</p>
                  </div>
                ) : (
                  <div className="flex flex-col">
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-4 max-h-[600px] overflow-y-auto pr-2">
                      <AnimatePresence mode="popLayout">
                        {tasks.map((task) => (
                          <TaskCard
                            key={task.id}
                            task={task}
                            onRetry={handleRetry}
                            onImageClick={setSelectedImage}
                            onDelete={handleDelete}
                            onCancel={handleCancel}
                          />
                        ))}
                      </AnimatePresence>
                    </div>
                    
                    {/* 加载更多 */}
                    {hasMoreHistory && (
                      <div className="mt-4 flex justify-center">
                        <button
                          onClick={loadMoreHistory}
                          disabled={isLoadingHistory}
                          className="px-6 py-2 bg-white/50 hover:bg-white/70 disabled:opacity-50 rounded-lg text-sm text-ink-gray border border-ink-stone/10 transition-colors"
                        >
                          {isLoadingHistory ? '加载中...' : `加载更多 (${tasks.length}/${historyTotal})`}
                        </button>
                      </div>
                    )}
                    
                    {/* 已加载全部 */}
                    {!hasMoreHistory && tasks.length > 0 && (
                      <div className="mt-4 text-center text-xs text-ink-faint">
                        已加载全部 {tasks.length} 条记录
                      </div>
                    )}
                  </div>
                )}
              </div>
            </motion.div>
          </div>
        </div>
      </main>
        </>
      )}
    </div>
  );
};

export default ImageGenerator;