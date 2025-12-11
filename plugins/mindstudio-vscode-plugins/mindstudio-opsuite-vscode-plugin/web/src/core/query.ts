import { Plugin } from 'vue';

import type { ViewQuery } from 'plugin:/core/view/ViewQuery';

import { useConnector } from './use-connector';

let resolveQuery: (value: ViewQuery) => void;
let thenableQuery: Promise<ViewQuery> = new Promise((resolve) => {
  resolveQuery = resolve;
});

export const queryPlugin: Plugin = {
  install() {
    const queryConnector = useConnector<null, ViewQuery>('viewQuery');
    queryConnector.receive((query) => {
      resolveQuery(query);
    });
  },
};

/**
 * 获取query
 */
export function getQuery(): Promise<ViewQuery> {
  return thenableQuery;
}
