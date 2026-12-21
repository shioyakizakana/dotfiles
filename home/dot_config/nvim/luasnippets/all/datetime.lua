local ls = require("luasnip")

local s = ls.snippet
local f = ls.function_node

-- UTCとの時差を ±HH:MM 形式で取得する
local function timezone_offset(timestamp)
  local local_time = os.date("*t", timestamp)
  local utc_time = os.date("!*t", timestamp)

  local day_diff

  -- 年をまたぐ場合にも対応する
  if local_time.year > utc_time.year then
    day_diff = 1
  elseif local_time.year < utc_time.year then
    day_diff = -1
  else
    day_diff = local_time.yday - utc_time.yday
  end

  local offset_minutes = day_diff * 1440 + (local_time.hour - utc_time.hour) * 60 + local_time.min - utc_time.min

  local sign = offset_minutes < 0 and "-" or "+"
  local absolute = math.abs(offset_minutes)

  return string.format("%s%02d:%02d", sign, math.floor(absolute / 60), absolute % 60)
end

-- タイムゾーン付きのローカル日時を取得する
local function local_datetime(format, separator)
  local now = os.time()

  return os.date(format, now) .. (separator or "") .. timezone_offset(now)
end

-- スニペット生成用の共通関数
local function create_snippet(trigger, description, callback)
  return s({
    trig = trigger,
    name = description,
    dscr = description,
  }, {
    f(callback, {}),
  })
end

return {
  create_snippet("date", "Current date", function()
    return os.date("%Y-%m-%d")
  end),

  create_snippet("time", "Current time", function()
    return os.date("%H:%M:%S")
  end),

  create_snippet("datetime", "Local datetime", function()
    return os.date("%Y-%m-%d %H:%M:%S")
  end),

  create_snippet("datetimez", "ISO 8601 local datetime", function()
    return local_datetime("%Y-%m-%dT%H:%M:%S")
  end),

  create_snippet("datetimeutc", "ISO 8601 UTC datetime", function()
    return os.date("!%Y-%m-%dT%H:%M:%SZ")
  end),

  create_snippet("datetimejst", "ISO 8601 JST datetime", function()
    return os.date("!%Y-%m-%dT%H:%M:%S", os.time() + 9 * 60 * 60) .. "+09:00"
  end),

  create_snippet("datetimelog", "Datetime for logs", function()
    return local_datetime("%Y-%m-%d %H:%M:%S", " ")
  end),

  create_snippet("datestamp", "Date for filenames", function()
    return os.date("%Y%m%d")
  end),

  create_snippet("timestamp", "Datetime for filenames", function()
    return os.date("%Y%m%d_%H%M%S")
  end),

  create_snippet("epoch", "Unix timestamp", function()
    return tostring(os.time())
  end),
}
