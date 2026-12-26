# include <stdio.h>
# include <stdlib.h>
# include <ctype.h>
# include <string.h>

typedef struct    //学生信息 
{   
    char xh[10];  //学号
    char xm[9];   //姓名,最多4个汉字
    char xb[3];   //性别
    int nl;       //年龄
}Student;

typedef struct    //课程信息
{
	char kh[8];   //课号
	char km[11];  //课名,最多5个汉字
    float xf;     //学分
}Course;

typedef struct    //选课信息
{
	char xh[10];  //学号
	char kh[8];   //课号
    float cj;     //成绩
}Select;

typedef struct    //成绩信息
{         
	char xh[9];  //学号
	float cj[10]; //不超过10门课程成绩
	float pj;     //加权平均分
	float zxf;    //总学分
}Score;

int display_main_menu();  //显示主菜单

void init(Student *,int * ,Course *,int * ,Select *,int *);//读取学生信息表，课程信息表，选课信息表
int create_cjlist(Select *, int, Course *, int, Score *);//建立成绩单

int input_stud(Student slist[],int scount); //修改或添加学生记录
int input_course(Course clist[],int ccount);//修改或添加课程记录
int input_select(Select sclist[],int sccount,Student slist[],int scount,Course clist[],int ccount);//修改或添加选课信息

void disp_stud(Student slist[],int scount);  //显示学生信息
void disp_course(Course clist[],int ccount); //显示课程信息
void disp_select(Select sclist[],int sccount); //显示选课信息
void disp_cjlist(Score cjlist[],int cjcount,Student slist[],int scount); //显示成绩单

int delete_stud(Student slist[],int scount);//按学号删除学生信息
int delete_course(Course clist[],int ccount);//按课号删除课程信息
int delete_select(Select sclist[],int sccount);//按学号和课程号删除选课信息

void query_stud(Student slist[],int scount);//按学号或姓名查询学生信息
void query_course(Course clist[],int ccount);//按课号或课程名查询课程信息
void query_cjlist(Score cjlist[],int cjcount,Student slist[],int scount);//按学号查询成绩信息

void sort_stud(Student slist[],int scount); //学生表按照学号升序排序
void sort_course(Course clist[],int ccount);//课程信息按照课程号升序排序
void sort_cjlist(Score *cjlist,int cjcount);//成绩单按照平均成绩降序排序

void write_to_file(Student slist[],int scount,Course clist[],int ccount,Select sclist[],int sccount);
//把学生信息表、课程信息表、选课信息表保存到文件中

int main()  //主程序入口
{
  Student slist[100];  //学生信息表，最多100人
  Course clist[10];    //课程信息表，最多10门课
  Select sclist[500]; //选课信息表，最多500条选课信息
  Score cjlist[100];   //成绩汇总单,最多记录100人成绩
  char c;
  int scount,ccount,sccount,cjcount; //学生人数、课程门数、选课记录数、成绩表记录数
  init(slist,&scount,clist,&ccount,sclist,&sccount);//读取学生信息表，课程信息表，选课信息表
  cjcount=create_cjlist(sclist,sccount,clist,ccount,cjlist);
  //建立成绩单，返回选课学生人数。选课表提供-学号、成绩；课程表提供-学分

  for(; ;)
  {
     switch( display_main_menu() )
     {
        case 1:
			   system("cls");
			   while(1)
                              {   
   				   printf("修改或添加 \n");
				   printf("1.学生名单;  2.课程信息;  3.选课信息;  0.返回\n");
				   printf("请给出你的选择(0--3): ");
				   fflush(stdin);
				   c=getchar();
				   if (c=='1')
				   {
					 scount=input_stud(slist,scount);
				         sort_stud(slist,scount);
				   }
				   else if (c=='2')
			            {
					        ccount=input_course(clist,ccount);
				            sort_course(clist,ccount);
				    }
 				   else if (c=='3')
				             { 
							sccount=input_select(sclist,sccount,slist,scount,clist,ccount);
					                cjcount=create_cjlist(sclist,sccount,clist,ccount,cjlist);//建立成绩单
					                sort_cjlist(cjlist,cjcount);						
				             }
				  else if (c=='0') break;
				 }
                 break;
        case 2:
		system("cls");
		 while(1)
               {   
				   printf("\n 1.显示学生信息;  2.显示课程信息;  3.显示选课信息;  4.显示成绩单;  0.返回\n");
				   printf(" 请给出你的选择(0--4): ");
				   fflush(stdin);
				   c=getchar();
				   if (c=='1')
				   {  
					   sort_stud(slist,scount);
					   disp_stud(slist,scount);
				   }
				   else if (c=='2')
				        { 
							sort_course(clist,ccount);
				            disp_course(clist,ccount);
				        }
				        else if (c=='3')
						        disp_select(sclist,sccount);
					else if ( c=='4' )
							      {
						               sort_cjlist(cjlist,cjcount);
						               disp_cjlist(cjlist,cjcount,slist,scount);
						          }
				       else if (c=='0') 
								          break;
				 }
				 break;
        case 3:
	           system("cls");
			   while(1)
               {   
				   printf("1.删除学生信息;  2.删除课程信息;  3.删除选课信息;  0.返回\n");
				   printf("请给出你的选择(0--3): ");
				   fflush(stdin);
				   c=getchar();
				   if (c=='1')  scount=delete_stud(slist,scount);
				   else if (c=='2') ccount=delete_course(clist,ccount);
				        else if (c=='3')
						     {
								 sccount=delete_select(sclist,sccount);
			                     cjcount=create_cjlist(sclist,sccount,clist,ccount,cjlist);//重新建立成绩单
						     }
				             else if(c=='0')  break;
				 }
                 break;
        case 4:
               system("cls");
			   while(1)
               {   
				   printf("1.查询学生信息;  2.查询课程信息;  3.查询成绩信息;  0.返回\n");
				   printf("请给出你的选择(0--3): ");
				   fflush(stdin);   
				   c=getchar();
				   if(c=='1') query_stud(slist,scount);
				   else if (c=='2') query_course(clist,ccount);
				        else if (c=='3')  query_cjlist(cjlist,cjcount,slist,scount);
				             else if(c=='0')  break;
				 }
	             break;
	    case 5:
             write_to_file(slist,scount,clist,ccount,sclist,sccount);
	         break;
        case 0:
             printf("再见!\n");
	         exit(0);
       }
       system("pause");
   }
  return 0;
}

int display_main_menu()
{  
	char c;
    do
    {
        system("cls");
        printf("\n\n\t\t\t         学生成绩管理系统\n");
        printf("\n\n\t\t\t          --你的学号和姓名\n\n");
        printf("\t\t\t 1.修改或添加学生、课程和选课信息\n");
        printf("\t\t\t 2.显示学生、课程和选课信息\n");
        printf("\t\t\t 3.删除学生、课程和选课信息\n");
        printf("\t\t\t 4.查询学生、课程和选课信息\n");
        printf("\t\t\t 5.保存学生、课程和选课信息到文件\n");
        printf("\t\t\t 0.退出\n");
        printf("\n\t\t\t   请选择 (0~5):  ");
        fflush(stdin);
	    c=getchar();
    }while (c<'0'||c>'5');
    return c-'0';
}

//读取学生信息表，课程信息表，选课信息表
void init(Student slist[],int *Scount,Course clist[],int *Ccount,Select sclist[],int *SCcount) 
{  
	printf("读取学生信息表，课程信息表，选课信息表\n");
	   //。。。。。。


          system("pause");

}

//由选课表、课程表创建成绩表
int create_cjlist(Select sclist[],int sccount,Course clist[],int ccount,Score cjlist[])
{                 //     选课表       选课记录数     课程表      课程数       成绩表       
	int i=-1,j,colum,cjcount=0;  //cjcount-选修成绩人数
	
	printf("由选课表、课程表创建成绩表\n");

	system("pause");

    return cjcount;
}

int input_stud(Student slist[],int scount)
{ 
	Student temp;
	int i; 
	char yes;

	printf("添加或修改学生信息表\n");
	system("pause");

    return scount;
}

int input_course(Course clist[],int ccount)
{ 
	Course temp;
	int i; 
	char yes;

	printf("添加或修改课程信息表\n");
	system("pause");

    return ccount;
}

int input_select(Select sclist[],int sccount,Student slist[],int scount,Course clist[],int ccount)
{ 
	Select temp;
	int i; 
	char yes;

	printf("添加或修改选课信息表\n");
	system("pause");

    return sccount;
}

void disp_stud(Student slist[],int scount)//显示学生信息
{
	printf("显示学生信息\n");
	system("pause");
}

void disp_course(Course clist[],int ccount)//显示课程信息
{
	printf("显示课程信息\n");
	system("pause");
}

void disp_select(Select sclist[],int sccount)//显示选课信息
{
	printf("显示选课信息\n");
	system("pause");
}

void disp_cjlist(Score cjlist[],int cjcount,Student slist[],int scount) //显示成绩信息
{ 
	printf("显示成绩信息\n");
	system("pause");
}

int delete_stud(Student slist[],int scount) //删除学生信息
{   
	char xh[10]; 
	int i,j,flag=0;
	char yes; 

	printf("显示学生信息\n");
	system("pause");

	return scount;
}

int delete_course(Course clist[],int ccount)  //删除课程信息
{   
	char kh[11]; 
	int i,j,flag=0;
	char yes; 

	printf("显示课程信息\n");
	system("pause");
 
	return ccount;
}

int delete_select(Select sclist[],int sccount)//删除选课信息
{
	char xh[10],kh[11]; 
	int i,j,flag=0;
	char yes; 
	 
	printf("显示选课信息\n");
	system("pause");
	 
	 return sccount;
}

void query_stud(Student slist[],int scount)//查询学生记录
{   
	char namexh[10]; 
	int i; 
	
	printf("按姓名或学号查询学生信息\n");
	system("pause");
}

void query_course(Course clist[],int ccount)//查询课程记录
{   
	char khkm[11]; 
	int i; 
	printf("按课程号或课程名查询课程信息\n");
	system("pause");
}

void query_cjlist(Score cjlist[],int cjcount,Student slist[],int scount)
{
	char xh[10];
	int i=0,j;

	printf("按学号查询成绩信息\n");
	system("pause");

}

void sort_stud(Student slist[],int scount) //按学号升序排序学生信息
{
	printf("按学号升序排序学生信息\n");
	system("pause");
}

void sort_course(Course clist[],int ccount)//按课程号升序排序课程信息
{
	printf("按课程号升序排序课程信息\n");
	system("pause");

}

void sort_cjlist(Score *cjlist,int cjcount)//按平均成绩降序排序成绩信息
{
	printf("按平均成绩降序排序成绩信息\n");
	system("pause");
}

//将学生信息、课程信息和成绩信息写入文件
void write_to_file(Student slist[],int scount,Course clist[],int ccount,Select sclist[],int sccount)
{    
	printf("将学生信息、课程信息和成绩信息写入文件\n");
	system("pause");
}
