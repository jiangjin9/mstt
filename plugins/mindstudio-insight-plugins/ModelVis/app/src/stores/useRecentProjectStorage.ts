import { atom, useAtom } from 'jotai';
import { useCallback, useEffect } from 'react';

const cacheAtom = atom<string[]>([]);

type RecentProjectStorageType = {
    recentProjectList: string[],
    recentProjCacheRead: () => void,
    recentProjCacheAdd: (value: string) => void,
    recentProjCacheRemove: (value: string) => void,
}

export const useRecentProjectStorage = (): RecentProjectStorageType => {
    const capacity: number = 7;
    const [cache, setCache] = useAtom<string[]>(cacheAtom);

    // 从 localStorage 初始化 cache
    const read = useCallback(() => {
        const str = localStorage.getItem('recentProj');
        if (str !== null) {
            const parsed = JSON.parse(str);
            if (Array.isArray(parsed)) {
                setCache(parsed);
            }
        }
    }, []);

    // 移除项目
    const remove = useCallback((value: string) => {
        setCache(prev => {
            const tmp = [...prev];
            const index = tmp.indexOf(value);
            if (index !== -1) {
                tmp.splice(index, 1);
            }

            // 同步更新 localStorage
            localStorage.setItem('recentProj', JSON.stringify(tmp));
            return tmp;
        });
    }, []);

    // 添加项目
    const add = useCallback((value: string) => {
        setCache(prev => {
            const tmp = [...prev];
            const index = tmp.indexOf(value);

            // 如果已存在，先移除
            if (index !== -1) {
                tmp.splice(index, 1);
            }
            // 如果超过容量，移除最老的一项
            else if (tmp.length >= capacity) {
                tmp.shift();
            }

            // 添加到最新
            tmp.push(value);

            // 持久化
            localStorage.setItem('recentProj', JSON.stringify(tmp));
            return tmp;
        });
    }, [capacity]);

    // 组件挂载时读取一次
    useEffect(() => {
        read();
    }, [read]);

    return {
        recentProjectList: cache,
        recentProjCacheRead: read,
        recentProjCacheAdd: add,
        recentProjCacheRemove: remove,
    };
};
