#!/usr/bin/env node
/**
 * POI 搜索 CLI
 * 用法:
 *   node poi-search.js --keywords=前滩蛋饼 --key=YOUR_KEY
 *   node poi-search.js --keywords=肯德基 --city=北京 --key=YOUR_KEY
 */
const { searchPOI } = require('../index');

function parseArgs() {
  const args = {};
  process.argv.slice(2).forEach(arg => {
    if (arg.startsWith('--')) {
      const [key, value] = arg.slice(2).split('=');
      args[key] = value;
    }
  });
  return args;
}

async function main() {
  const args = parseArgs();
  if (args.key) process.env.AMAP_KEY = args.key;

  if (!args.keywords) {
    console.error('缺少必需参数: --keywords');
    console.log('用法: node poi-search.js --keywords=关键词 --key=高德Key [--city=城市]');
    process.exit(1);
  }

  const apiKey = process.env.AMAP_KEY || process.env.AMAP_WEBSERVICE_KEY;
  if (!apiKey) {
    console.error('请通过 --key 传入高德 Web Service Key');
    process.exit(1);
  }

  const params = {
    keywords: args.keywords,
    city: args.city || '',
    page: parseInt(args.page) || 1,
    offset: parseInt(args.offset) || 10,
    cityLimit: Boolean(args.city),
  };

  try {
    const result = await searchPOI(params);
    if (result && result.pois && result.pois.length > 0) {
      console.log(JSON.stringify(result, null, 2));
    } else {
      console.log(JSON.stringify({ count: 0, pois: [] }));
    }
  } catch (error) {
    console.error('执行失败:', error.message);
    process.exit(1);
  }
}

main();
