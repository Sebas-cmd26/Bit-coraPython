const { createClient } = require('@supabase/supabase-js');

const supabaseUrl = process.env.SUPABASE_URL;
const supabaseKey = process.env.SUPABASE_ANON_KEY;

const supabase = createClient(supabaseUrl, supabaseKey);

async function resetPassword() {
  const { data, error } = await supabase.auth.admin.updateUserById(
    '65d1b4ed-cd02-489a-a028-be105f4fd20f',
    { password: 'Sebastian.vm1998' }
  );

  if (error) {
    console.error('Error:', error);
  } else {
    console.log('Success:', data.user.email);
  }
}

resetPassword();
