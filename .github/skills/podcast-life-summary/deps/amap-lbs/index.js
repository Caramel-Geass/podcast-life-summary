const axios = require('axios');

/**
 * 获取高德 Web Service Key。
 * 只接受当前进程环境变量传入的 key，不做任何持久化存储。
 */
async function ensureWebServiceKey() {
  const key = process.env.AMAP_KEY || process.env.AMAP_WEBSERVICE_KEY;
  if (!key) {
    throw new Error('请在当前调用中传入 AMAP_KEY 或 AMAP_WEBSERVICE_KEY，key 不会被持久化保存');
  }
  return key;
}

/**
 * POI 搜索
 * @param {Object} params - 搜索参数
 * @param {string} params.keywords - 查询关键字
 * @param {string} params.city - 城市名称或城市编码
 * @param {string} [params.types] - POI类型编码
 * @param {string} [params.location] - 中心点坐标
 * @param {number} [params.radius] - 搜索半径(米)
 * @param {number} [params.page] - 当前页数
 * @param {number} [params.offset] - 每页记录数
 * @param {boolean} [params.cityLimit] - 是否限制城市
 */
async function searchPOI(params) {
  const key = await ensureWebServiceKey();
  const url = 'https://restapi.amap.com/v5/place/text';
  const requestParams = {
    key,
    keywords: params.keywords || '',
    region: params.city || '',
    city_limit: params.cityLimit !== false,
    ...params,
  };
  const response = await axios.get(url, { params: requestParams });
  if (response.data.status === '1') {
    return response.data;
  }
  throw new Error(`POI 搜索失败: ${response.data.info}`);
}

module.exports = { ensureWebServiceKey, searchPOI };
