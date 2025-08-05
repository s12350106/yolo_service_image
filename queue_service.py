import asyncio
import uuid
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import json
import logging

# 設置日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TaskStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing" 
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class Task:
    id: str
    image_data: bytes
    content_type: str
    status: TaskStatus
    created_at: float
    result: Optional[Dict[Any, Any]] = None
    error: Optional[str] = None
    processing_time: Optional[float] = None

    def get_image_data(self) -> bytes:
            """獲取原始圖片數據"""
            return self.image_data

class AsyncQueueService:
    """使用 asyncio.Queue 的隊列服務（適合單機）"""
    
    def __init__(self, max_queue_size: int = 100, max_workers: int = 2):
        self.queue = asyncio.Queue(maxsize=max_queue_size)
        self.tasks: Dict[str, Task] = {}
        self.max_workers = max_workers
        self.workers = []
        self.is_running = False
        
    async def start_workers(self, detector_func):
        """啟動工作者"""
        self.is_running = True
        self.detector_func = detector_func
        
        for i in range(self.max_workers):
            worker = asyncio.create_task(self._worker(f"worker-{i}"))
            self.workers.append(worker)
        
        logger.info(f"Started {self.max_workers} workers")
    
    async def stop_workers(self):
        """停止工作者"""
        self.is_running = False
        
        # 取消所有工作者
        for worker in self.workers:
            worker.cancel()
        
        # 等待工作者完成
        await asyncio.gather(*self.workers, return_exceptions=True)
        self.workers.clear()
        
        logger.info("All workers stopped")
    
    async def submit_task(self, image_data: bytes, content_type: str) -> str:
        """提交任務到隊列"""
        task_id = str(uuid.uuid4())
        task = Task(
            id=task_id,
            image_data=image_data,
            content_type=content_type,
            status=TaskStatus.PENDING,
            created_at=time.time()
        )
        
        try:
            # 如果隊列滿了，立即拋出異常
            self.queue.put_nowait(task)
            self.tasks[task_id] = task
            logger.info(f"Task {task_id} submitted to queue")
            return task_id
        except asyncio.QueueFull:
            raise Exception("隊列已滿，請稍後再試")
    
    async def get_task_status(self, task_id: str) -> Optional[Task]:
        """獲取任務狀態"""
        return self.tasks.get(task_id)
    
    async def get_queue_info(self) -> Dict[str, Any]:
        """獲取隊列信息"""
        pending_count = sum(1 for task in self.tasks.values() 
                          if task.status == TaskStatus.PENDING)
        processing_count = sum(1 for task in self.tasks.values() 
                             if task.status == TaskStatus.PROCESSING)
        
        return {
            "queue_size": self.queue.qsize(),
            "pending_tasks": pending_count,
            "processing_tasks": processing_count,
            "total_tasks": len(self.tasks),
            "workers": len(self.workers),
            "is_running": self.is_running
        }
    
    async def _worker(self, worker_name: str):
        """工作者協程"""
        logger.info(f"Worker {worker_name} started")
        
        while self.is_running:
            try:
                # 從隊列取出任務
                task = await asyncio.wait_for(self.queue.get(), timeout=1.0)
                
                # 更新任務狀態
                task.status = TaskStatus.PROCESSING
                start_time = time.time()
                
                logger.info(f"Worker {worker_name} processing task {task.id}")
                
                try:
                    # 執行檢測
                    result = await asyncio.get_event_loop().run_in_executor(
                        None, self.detector_func, task.image_data
                    )
                    
                    # 任務完成
                    task.result = result
                    task.status = TaskStatus.COMPLETED
                    task.processing_time = time.time() - start_time
                    
                    logger.info(f"Task {task.id} completed in {task.processing_time:.3f}s")
                    
                except Exception as e:
                    # 任務失敗
                    task.error = str(e)
                    task.status = TaskStatus.FAILED
                    task.processing_time = time.time() - start_time
                    
                    logger.error(f"Task {task.id} failed: {str(e)}")
                
                finally:
                    # 標記任務完成
                    self.queue.task_done()
                    
            except asyncio.TimeoutError:
                # 沒有任務，繼續等待
                continue
            except asyncio.CancelledError:
                # 工作者被取消
                break
            except Exception as e:
                logger.error(f"Worker {worker_name} error: {str(e)}")
        
        logger.info(f"Worker {worker_name} stopped")
